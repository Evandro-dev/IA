import { submitTurn, type Retry } from './submitTurn';
import { useEffect, useRef, useState } from 'react';
import { useChatRoute } from './useChatRoute';
import { openChannel } from '@shared/browser/channel';
import { createMemoryStore } from '@shared/storage';
import {
  explain,
  get,
  chatInfo,
  message,
  type Session,
  type Item,
  type Message,
  type Tool,
  type Chat,
  type Capabilities,
  type Attachment,
} from '@shared/api';
import { getComposerState, setComposerText } from './composer/composerStore';

const pageSize = 40;

export function useChat(
  session: Session | null,
  caps: Capabilities | undefined,
  login: () => void,
) {
  const [project, choose] = useState<Item>();
  const projectRef = useRef<Item | undefined>(undefined);
  const [current, setCurrent] = useState<Chat>();
  const [rows, setRows] = useState<Message[]>([]);
  // Only the message feed subscribes to streamed fragments.
  const [live] = useState(() => createMemoryStore({ text: '' }));
  function setLive(text: string) {
    live.set({ text });
  }
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(false);
  const [invalid, setInvalid] = useState(false);
  const [older, setOlder] = useState(false);
  const [draft, setDraft] = useState(0);
  const [reuse, setReuse] = useState<Attachment[]>([]);
  const [revision, setRevision] = useState(0);
  const drafts = useRef(new Map<string, string>());
  const active = useRef('');
  const request = useRef<AbortController | null>(null);
  const fetching = useRef<AbortController | null>(null);
  const channel = useRef<BroadcastChannel | null>(null);
  const retry = useRef<Retry | null>(null);

  function notify(removed?: string) {
    setRevision((r) => r + 1);
    channel.current?.postMessage(removed ? { removed } : { refresh: true });
  }
  function restoreDraft(id: string, nextProject?: Item) {
    const key = active.current || projectRef.current?.id || '';
    const text = getComposerState().text;
    if (text) drafts.current.set(key, text);
    else drafts.current.delete(key);
    active.current = id;
    projectRef.current = nextProject;
    choose(nextProject);
    setComposerText(drafts.current.get(id || nextProject?.id || '') ?? '');
    setDraft((n) => n + 1);
    setReuse([]);
  }
  async function load(id: string, more = false) {
    if (!session || !id || request.current) return;
    fetching.current?.abort();
    const c = new AbortController();
    fetching.current = c;
    setLoading(true);
    try {
      if (id === 'invalid') throw new Error('Link de conversa inválido.');
      const path = '/conversations/' + id;
      const [info, messages] = await Promise.all([
        get(path, chatInfo, c.signal),
        get(
          path + '/messages?limit=' + pageSize + (more && rows[0] ? '&before=' + rows[0].id : ''),
          message.array(),
          c.signal,
        ),
      ]);
      if (c.signal.aborted || id !== active.current) return;
      if (info.id !== id) throw new Error('A conversa recebida não corresponde ao link.');
      setCurrent(info);
      setRows((prev) => (more ? [...messages, ...prev] : messages));
      setOlder(messages.length === pageSize);
      setError('');
      setInvalid(false);
    } catch (e) {
      if (!c.signal.aborted) {
        if (!more) {
          setRows([]);
          setCurrent(undefined);
          setInvalid(true);
        }
        setError(explain(e));
      }
    } finally {
      if (!c.signal.aborted) setLoading(false);
    }
  }
  function switchChat(id = '', discard = false, nextProject?: Item) {
    fetching.current?.abort();
    fetching.current = null;
    request.current?.abort();
    request.current = null;
    setLoading(false);
    setBusy(false);
    setOlder(false);
    setInvalid(false);
    setError('');
    setLive('');
    setRows([]);
    setCurrent(undefined);
    const old = active.current;
    if (discard) setComposerText('');
    restoreDraft(id, nextProject);
    if (discard) drafts.current.delete(old);

    if (id) void load(id);
    return true;
  }
  function deleted(id: string) {
    drafts.current.delete(id);
    if (active.current === id) {
      switchChat('', true);
      home();
    }
    notify(id);
  }
  function logout() {
    drafts.current.clear();
    retry.current = null;
    setComposerText('');
    switchChat('', true);
    home(true);
    channel.current?.postMessage({ logout: true });
  }
  const owner = session?.id ?? session?.username;
  const { blocker, home, newChat, acceptedRoute, returnPath } = useChatRoute({
    owner,
    active,
    request,
    fetching,
    open: (id, p) => switchChat(id, false, p),
  });
  useEffect(() => {
    if (!owner) return;
    function refresh() {
      setRevision((n) => n + 1);
      if (!request.current && active.current) void load(active.current);
    }
    const sync = openChannel('ia-chat-v1:' + owner);
    channel.current = sync;
    if (sync)
      sync.onmessage = ({ data }: { data: unknown }) => {
        if (!data || typeof data !== 'object') return;
        if ('logout' in data) {
          location.replace('/');
          return;
        }
        if ('removed' in data && typeof data.removed === 'string') {
          drafts.current.delete(data.removed);
          if (data.removed === active.current) {
            switchChat('', true);
            home();
          }
        }
        refresh();
      };
    window.addEventListener('online', refresh);
    return () => {
      window.removeEventListener('online', refresh);
      sync?.close();
      channel.current = null;
      fetching.current?.abort();
      request.current?.abort();
    };
  }, [owner]);
  useEffect(() => {
    if (!current || current.state !== 'running' || busy || loading) return;
    const tick = setTimeout(() => void load(current.id), 4000);
    return () => clearTimeout(tick);
  }, [current, busy, loading]);
  function attach(f: Attachment) {
    setReuse((prev) => (prev.some((x) => x.id === f.id) ? prev : [...prev, f]));
  }
  async function submit(files: File[], tools: Tool[]) {
    if (!session) {
      login();
      return false;
    }
    if (!caps?.enabled) {
      setError('A OpenAI está desativada. As tarefas locais continuam disponíveis.');
      return false;
    }
    if (request.current || loading || invalid || current?.state === 'running') return false;
    return submitTurn({
      files,
      tools,
      session,
      project,
      current,
      reuse,
      request,
      retry,
      setRows,
      setLive,
      setError,
      setBusy,
      notify,
      onRecover(id) {
        switchChat(id, true);
        acceptedRoute(id);
      },
      onAccept(id, title) {
        drafts.current.delete(active.current || projectRef.current?.id || '');
        if (!current) {
          active.current = id;
          acceptedRoute(id);
          setCurrent({
            id,
            title,
            project_id: project?.id ?? null,
            archived: false,
            pinned: false,
          });
        }
        setReuse([]);
        setComposerText('');
        setDraft((n) => n + 1);
      },
    });
  }
  return {
    current,
    rows,
    live,
    error,
    busy,
    loading,
    invalid,
    draft,
    older,
    revision,
    reuse,
    attach,
    unselect: (id: string) => setReuse((prev) => prev.filter((f) => f.id !== id)),
    retryHistory:
      invalid && !loading && active.current !== 'invalid'
        ? () => void load(active.current)
        : undefined,
    loadOlder: () => void load(active.current, true),
    refresh: () => {
      notify();
      void load(active.current);
    },
    blocker,
    returnPath,
    newChat,
    project,
    deleted,
    logout,
    submit,
    cancel: () => request.current?.abort(),
  };
}
