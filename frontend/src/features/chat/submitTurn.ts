import { z } from 'zod';
import type { RefObject, Dispatch, SetStateAction } from 'react';
import {
  change,
  explain,
  get,
  stream,
  upload,
  type Message,
  type Item,
  type Attachment,
  type ReusableFile,
  type Chat,
  type Tool,
  type Session,
} from '@shared/api';
import { getComposerState } from './composer/composerStore';
const receipt = z.object({ id: z.uuid(), state: z.string() });
export type Retry = { id: string; key: string; files: File[] };
type Turn = {
  files: File[];
  tools: Tool[];
  session: Session;
  project?: Item;
  current?: Chat;
  reuse: ReusableFile[];
  request: RefObject<AbortController | null>;
  retry: RefObject<Retry | null>;
  setRows: Dispatch<SetStateAction<Message[]>>;
  setLive: (value: string) => void;
  setError: (value: string) => void;
  setBusy: (value: boolean) => void;
  notify: () => void;
  onRecover: (id: string) => void;
  onAccept: (id: string, title: string) => void;
};
export async function submitTurn({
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
  onRecover,
  onAccept,
}: Turn) {
  const { text, selectedMode } = getComposerState();
  const key = JSON.stringify([current?.id, project?.id, text, selectedMode, tools, reuse]);
  const previous = retry.current;
  const token =
    previous &&
    previous.key === key &&
    files.length === previous.files.length &&
    files.every((f, i) => previous.files[i] === f)
      ? previous.id
      : crypto.randomUUID();
  const c = new AbortController();
  request.current = c;
  const own = () => request.current === c;
  setBusy(true);
  setError('');
  const ids: string[] = [];
  const attachments: Attachment[] = [...reuse];
  let sent = false;
  let accepted = false;
  let answer = '';
  let frame = 0;
  const accept = (id: string, title: string) => {
    if (!own() || accepted) return;
    accepted = true;
    retry.current = null;
    onAccept(id, title);
    setRows((old) => [...old, { id: token, role: 'user', text, details: { files: attachments } }]);
    notify();
  };
  try {
    if (token === previous?.id) {
      const existing = await get('/runs/' + token, receipt, c.signal).catch(() => null);
      if (existing && own()) {
        retry.current = null;
        request.current = null;
        setBusy(false);
        onRecover(existing.id);
        return false;
      }
    }
    for (const f of files) {
      const result = await upload(f, session.csrf, c.signal, (n) => {
        if (own()) setLive(f.name + ' · ' + n + '%');
      });
      attachments.push(result);
      ids.push(result.id);
    }
    if (!own()) return false;
    sent = true;
    retry.current = { key, id: token, files };
    setLive('Processando…');
    const metadata = await stream(
      current?.id,
      session.csrf,
      {
        text,
        attachments: attachments.map((x) => x.id),
        mode: selectedMode,
        request_id: token,
        ...(!current ? { project_id: project?.id } : {}),
        ...Object.fromEntries(tools.map((k) => [k, true])),
      },
      c.signal,
      (chunk) => {
        if (!own()) return;
        answer += chunk;
        if (!frame)
          frame = requestAnimationFrame(() => {
            if (own()) setLive(answer);
            frame = 0;
          });
      },
      (label) => {
        if (own() && !answer) setLive(label);
      },
      (info) => accept(info.conversation_id, info.title),
    );
    if (!own()) return false;
    if (!accepted) throw new Error('A conversa não foi confirmada.');
    setRows((old) => [
      ...old,
      { id: crypto.randomUUID(), role: 'assistant', text: answer, details: metadata },
    ]);
    notify();
    return true;
  } catch (e) {
    if (!sent)
      await Promise.allSettled(
        ids.map((id) => change('DELETE', '/files/' + id, session.csrf, z.unknown())),
      );
    if (!own()) return false;
    if (!accepted && sent) {
      const existing = await get('/runs/' + token, receipt).catch(() => null);
      if (!own()) return false;
      if (existing) {
        retry.current = null;
        request.current = null;
        setBusy(false);
        setLive('');
        onRecover(existing.id);
        return false;
      }
    }
    if (accepted)
      setRows((old) =>
        old.map((m) =>
          m.id === token ? { ...m, state: c.signal.aborted ? 'cancelled' : 'failed' } : m,
        ),
      );
    setError(c.signal.aborted ? 'Envio interrompido.' : explain(e));
    notify();
    return false;
  } finally {
    cancelAnimationFrame(frame);
    if (own()) {
      setBusy(false);
      setLive('');
      request.current = null;
    }
  }
}
