import { useEffect, useState } from 'react';
import type { z } from 'zod';
import { get, explain } from '@shared/api';

export function useResource<T>(url: string | null, schema: z.ZodType<T>) {
  const [value, set] = useState<T>();
  const [error, fail] = useState('');
  const [loading, wait] = useState(true);
  const [tick, refresh] = useState(0);
  useEffect(() => {
    wait(url !== null);
    fail('');
    set(undefined);
    if (url === null) return;
    const controller = new AbortController();
    void get(url, schema, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) set(data);
      })
      .catch((e: unknown) => {
        if (!controller.signal.aborted) fail(explain(e));
      })
      .finally(() => {
        if (!controller.signal.aborted) wait(false);
      });
    return () => controller.abort();
  }, [url, schema, tick]);
  return {
    value: url ? value : undefined,
    set,
    loading,
    error: url ? error : '',
    reload: () => refresh((n) => n + 1),
  };
}
