import { z } from 'zod';
import { useState, useEffect } from 'react';
import { type Item, get, item, explain } from '@shared/api';
export function useProjects(active: boolean, target?: string) {
  const [items, set] = useState<Item[]>([]),
    [offset, page] = useState(0),
    [more, hasMore] = useState(false),
    [detailError, failDetail] = useState(''),
    [error, fail] = useState(''),
    [tick, refresh] = useState(0),
    [detail, select] = useState<Item>();
  useEffect(() => {
    if (!active) {
      set([]);
      page(0);
      hasMore(false);
      fail('');
      return;
    }
    const c = new AbortController();
    void get('/projects?limit=100&offset=' + offset, item.array(), c.signal)
      .then((rows) => {
        if (c.signal.aborted) return;
        set((old) =>
          offset ? [...old, ...rows.filter((r) => !old.some((p) => p.id === r.id))] : rows,
        );
        hasMore(rows.length === 100);
        fail('');
      })
      .catch((e: unknown) => {
        if (!c.signal.aborted) fail(explain(e));
      });
    return () => c.abort();
  }, [active, offset, tick]);
  const current = items.find((p) => p.id === target);
  useEffect(() => {
    select(undefined);
    failDetail('');
    if (target === undefined || current || !active) return;
    if (!z.uuid().safeParse(target).success) {
      failDetail('Link de projeto inválido.');
      return;
    }
    const c = new AbortController();
    void get('/projects/' + target, item, c.signal)
      .then((row) => {
        if (!c.signal.aborted && row.id === target) select(row);
      })
      .catch((e: unknown) => {
        if (!c.signal.aborted) failDetail(explain(e));
      });
    return () => c.abort();
  }, [current, target, active, tick]);
  return {
    items,
    more,
    error: detailError || error,
    current: current ?? (detail && detail.id === target ? detail : undefined),
    moreItems: () => page(offset + 100),
    refresh: () => {
      fail('');
      page(0);
      refresh((n) => n + 1);
    },
  };
}
export type Projects = ReturnType<typeof useProjects>;
