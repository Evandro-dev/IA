import { accessOptions as options } from './contracts';
import type { z } from 'zod';
import { useEffect, useState } from 'react';
import { get } from '@shared/api';

export function useOptions() {
  const [data, set] = useState<z.infer<typeof options>>();
  useEffect(() => {
    const c = new AbortController();
    void get('/auth/options', options, c.signal)
      .then(set)
      .catch(() => undefined);
    return () => c.abort();
  }, []);
  return data;
}
