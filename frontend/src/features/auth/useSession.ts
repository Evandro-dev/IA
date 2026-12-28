import { useCallback, useEffect, useState } from 'react';
import axios from 'axios';
import { identity, get, type Session } from '@shared/api';
import { setComposerMode, setComposerText } from '@/features/chat/composer/composerStore';

export function useSession() {
  const [session, set] = useState<Session | null>(null);
  const [state, setState] = useState<'loading' | 'ready' | 'offline'>('loading');
  const [revision, refresh] = useState(0);
  const update = useCallback((next: Session | null, notify = true) => {
    if (!next) {
      setComposerMode('auto');
      setComposerText('');
    }
    set(next);
    setState('ready');
    if (notify) {
      const sync = new BroadcastChannel('ia-session');
      sync.postMessage('refresh');
      sync.close();
    }
  }, []);
  useEffect(() => {
    const sync = new BroadcastChannel('ia-session');
    let controller: AbortController | undefined;
    const check = (event?: Event | MessageEvent | boolean) => {
      controller?.abort();
      const c = new AbortController();
      controller = c;
      void get('/auth/session?optional=true', identity.nullable(), c.signal, event === true)
        .then((s) => {
          if (c.signal.aborted) return;
          if (!s) {
            if (session) location.replace('/login');
            else setState('ready');
            return;
          }
          if (session && session.id !== s.id) {
            location.replace('/');
            return;
          }
          if (
            !session ||
            s.csrf !== session.csrf ||
            s.display_name !== session.display_name ||
            s.username !== session.username ||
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
    sync.onmessage = check;
    if (!session || revision) check();
    const resume = () => {
      if (session && document.visibilityState === 'visible') check();
    };
    document.addEventListener('visibilitychange', resume);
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
      sync.close();
      document.removeEventListener('visibilitychange', resume);
      controller?.abort();
      clearInterval(timer);
      window.removeEventListener('ia-session-check', check);
      window.removeEventListener('keydown', activity);
      window.removeEventListener('pointerdown', activity);
    };
  }, [session, revision, update]);
  return { session, state, update, retry: () => refresh((n) => n + 1) };
}
