import { useEffect, useRef, useState } from 'react';
import { change, explain, get, preferences, type Session } from '@shared/api';
import { getComposerState, setComposerMode } from '../chat/composer/composerStore';
export const modes = [
  ['auto', 'Smart Mode'],
  ['thinking', 'Deep Thinking'],
  ['fast', 'Turbo Chat'],
] as const;
type Mode = (typeof modes)[number][0];
export type ModeControl = ReturnType<typeof useResponseMode>;
export function useResponseMode(session: Session | null) {
  const [error, fail] = useState(''),
    [busy, wait] = useState(false);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => {
    fail('');
    wait(!!session);
    if (!session) return;
    const c = new AbortController();
    pending.current = c;
    void get('/settings', preferences, c.signal)
      .then((p) => {
        if (!c.signal.aborted) setComposerMode(p.mode);
      })
      .catch((e: unknown) => {
        if (!c.signal.aborted) fail(explain(e));
      })
      .finally(() => {
        if (!c.signal.aborted) {
          pending.current = null;
          wait(false);
        }
      });
    return () => {
      pending.current?.abort();
      pending.current = null;
    };
  }, [session?.id, session?.username]);
  async function save(mode: Mode) {
    if (pending.current) return;
    const old = getComposerState().selectedMode;
    setComposerMode(mode);
    if (!session) return;
    const c = new AbortController();
    pending.current = c;
    wait(true);
    fail('');
    try {
      const saved = await change('PUT', '/settings', session.csrf, preferences, { mode }, c.signal);
      if (!c.signal.aborted) setComposerMode(saved.mode);
    } catch (e) {
      if (!c.signal.aborted) {
        setComposerMode(old);
        fail(explain(e));
      }
    } finally {
      if (!c.signal.aborted) {
        pending.current = null;
        wait(false);
      }
    }
  }
  return { busy, error, save };
}
