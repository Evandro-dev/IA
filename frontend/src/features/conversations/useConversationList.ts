import { useState, useEffect } from 'react';
import { get, chatInfo, type Chat, explain } from '@shared/api';
import { appendPage } from '@shared/api/pagination';
const size = 24;
export function useConversationList(revision: number, project?: string, q = '', state = 'active') {
  const [rows, set] = useState<Chat[]>([]);
  const [busy, loading] = useState(true),
    [more, extend] = useState(false),
    [error, fail] = useState('');
  const [cursor, next] = useState(''),
    [tick, retry] = useState(0);
  useEffect(() => {
    next('');
    set([]);
    extend(false);
  }, [project, q, state, revision]);
  useEffect(() => {
    const c = new AbortController();
    loading(true);
    fail('');
    const query = new URLSearchParams({ limit: String(size), state, q: q.trim() });
    if (project) query.set('project_id', project);
    if (cursor) query.set('cursor', cursor);
    const timer = setTimeout(
      () => {
        void get('/conversations?' + query.toString(), chatInfo.array(), c.signal)
          .then((data) => {
            if (c.signal.aborted) return;
            set((old) => (cursor ? appendPage(old, data) : data));
            extend(data.length === size);
          })
          .catch((e: unknown) => {
            if (!c.signal.aborted) fail(explain(e));
          })
          .finally(() => {
            if (!c.signal.aborted) loading(false);
          });
      },
      q ? 280 : 0,
    );
    return () => {
      clearTimeout(timer);
      c.abort();
    };
  }, [cursor, project, q, state, revision, tick]);
  return {
    rows,
    busy,
    error,
    more: more && !error,
    next: () => next(rows.at(-1)?.id ?? ''),
    retry: () => retry((n) => n + 1),
  };
}
