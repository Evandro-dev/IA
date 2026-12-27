import { useEffect, useState, useSyncExternalStore } from 'react';
import { z } from 'zod';
import {
  createMemoryStore,
  readLocalJson,
  writeLocalJson,
  removeLocalValue,
} from '@shared/storage';

const schema = z.object({
  theme: z.enum(['system', 'light', 'dark']),
  collapsed: z.boolean(),
  projects: z.boolean(),
  pinned: z.boolean(),
  recent: z.boolean(),
});
export type Visual = z.infer<typeof schema>;
const defaults: Visual = {
  theme: 'system',
  collapsed: false,
  projects: true,
  pinned: true,
  recent: true,
};
const visual = createMemoryStore(defaults);

function useMedia(query: string) {
  const [matches, set] = useState(() => matchMedia(query).matches);
  useEffect(() => {
    const media = matchMedia(query);
    const sync = () => set(media.matches);
    sync();
    media.addEventListener('change', sync);
    return () => media.removeEventListener('change', sync);
  }, [query]);
  return matches;
}

export function useVisual(id?: string) {
  const key = id ? 'ia:ui:v1:' + id : null;
  const value = useSyncExternalStore(visual.subscribe, visual.get);
  const dark = useMedia('(prefers-color-scheme: dark)');
  const mobile = useMedia('(max-width: 767px)');
  const tablet = useMedia('(max-width: 1023px)');
  const narrow = useMedia('(max-width: 839px)');
  useEffect(() => {
    const sync = () => visual.set(key ? readLocalJson(key, schema, defaults) : defaults);
    sync();
    window.addEventListener('storage', sync);
    return () => window.removeEventListener('storage', sync);
  }, [key]);
  useEffect(() => {
    document.documentElement.dataset.theme =
      value.theme === 'system' ? (dark ? 'dark' : 'light') : value.theme;
  }, [dark, value.theme]);
  function patch(v: Partial<Visual>) {
    visual.patch(v);
    if (key) writeLocalJson(key, visual.get());
  }
  function reset() {
    visual.set(defaults);
    if (key) removeLocalValue(key);
  }
  return { value, patch, reset, mobile, tablet, narrow };
}
export type Appearance = ReturnType<typeof useVisual>;
