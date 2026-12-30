import { useCallback, useEffect, useRef, useState } from 'react';
import axios from 'axios';
import { identity, get, type Session } from '@shared/api';
import { openChannel } from '@shared/browser/channel';
import { setComposerMode, setComposerText } from '@/features/chat/composer/composerStore';

export function useSession() {
  const [session, set] = useState<Session | null>(null);
  const [state, setState] = useState<'loading' | 'ready' | 'offline'>('loading');
  const [revision, refresh] = useState(0);
  const channel = useRef<BroadcastChannel | null>(null);
  const pending = useRef<AbortController | null>(null);
  const update = useCallback((next: Session | null, notify = true) => {
    // A session probe started before a sign-in or rotation must not restore the old identity.
    pending.current?.abort();
    if (!next) {
      setComposerMode('auto');
      setComposerText('');
    }
    set(next);
    setState('ready');
    if (notify) channel.current?.postMessage('refresh');
  }, []);
  useEffect(() => {
    const sync = openChannel('ia-session');
    channel.current = sync;
    const check = (event?: Event | MessageEvent | boolean) => {
      pending.current?.abort();
      const c = new AbortController();
      pending.current = c;
      void get('/auth/session?optional=true', identity.nullable(), c.signal, event === true)
        .then((s) => {
          if (c.signal.aborted) return;
          if (!s) {
            if (session) location.replace('/login');
            else setState('ready');
            return;
          }
          if (session && (session.id ?? session.username) !== (s.id ?? s.username)) {
            location.replace('/');
            return;
          }
          if (
            !session ||
            s.csrf !== session.csrf ||
            s.display_name !== session.display_name ||
            s.username !== session.username ||
            s.method !== session.method ||
            s.admin !== session.admin ||
            s.expires_at !== session.expires_at ||
            s.has_password !== session.has_password
          )
            update(s, false);
          setState('ready');
        })
        .catch((e: unknown) => {
          if (c.signal.aborted) return;
          if (axios.isAxiosError(e) && e.response?.status === 401) {
            if (session) {
              location.replace('/login');
              return;
            }
            setState('ready');
          } else setState('offline');
        });
    };
    if (sync) sync.onmessage = check;
    if (!session || revision) check();
    const resume = () => {
      if ((session || !sync) && document.visibilityState === 'visible') check();
    };
    document.addEventListener('visibilitychange', resume);
    const restored = (event: PageTransitionEvent) => {
      if (event.persisted) check();
    };
    window.addEventListener('pageshow', restored);
    if (!sync) window.addEventListener('focus', resume);
    window.addEventListener('ia-session-check', check);
    let last = Date.now();
    const activity = () => {
      if (session && Date.now() - last >= 300000) {
        last = Date.now();
        check(true);
      }
    };
    window.addEventListener('keydown', activity);
    window.addEventListener('pointerdown', activity);
    const timer = session ? window.setInterval(check, 60000) : undefined;
    return () => {
      sync?.close();
      channel.current = null;
      window.removeEventListener('focus', resume);
      window.removeEventListener('pageshow', restored);
      document.removeEventListener('visibilitychange', resume);
      pending.current?.abort();
      clearInterval(timer);
      window.removeEventListener('ia-session-check', check);
      window.removeEventListener('keydown', activity);
      window.removeEventListener('pointerdown', activity);
    };
  }, [session, revision, update]);
  return { session, state, update, retry: () => refresh((n) => n + 1) };
}
