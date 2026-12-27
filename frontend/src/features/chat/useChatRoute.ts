import { useLayoutEffect, useRef, type RefObject } from 'react';
import { useLocation, useNavigate, useBlocker } from 'react-router';
import { z } from 'zod';
import type { Item } from '@shared/api';

interface Options {
  owner?: string;
  active: RefObject<string>;
  request: RefObject<AbortController | null>;
  fetching: RefObject<AbortController | null>;
  open: (id: string, project?: Item) => void;
}

function fresh(state: unknown) {
  return state && typeof state === 'object' && 'fresh' in state && typeof state.fresh === 'string'
    ? state.fresh
    : undefined;
}

export function useChatRoute({ owner, active, request, fetching, open }: Options) {
  const go = useNavigate();
  const location = useLocation();
  const { pathname, key } = location;
  const destination = useRef(pathname);
  const pending = useRef<{ token: string; project?: Item } | null>(null);
  const blocker = useBlocker(({ nextLocation }) => {
    const next = nextLocation.pathname;
    if (!request.current || !(next === '/' || next.startsWith('/c/'))) return false;
    return (
      next !== (active.current ? '/c/' + active.current : '/') ||
      (!!pending.current && pending.current.token === fresh(nextLocation.state))
    );
  });
  useLayoutEffect(() => {
    destination.current = pathname;
    if (!owner || !(pathname === '/' || pathname.startsWith('/c/'))) return;
    const target =
      pathname === '/' ? '' : (z.uuid().safeParse(pathname.slice(3)).data ?? 'invalid');
    const draft = pending.current;
    if (!target && draft && draft.token === fresh(location.state)) {
      pending.current = null;
      open('', draft.project);
    } else if (target !== active.current || (target && fetching.current?.signal.aborted))
      open(target);
  }, [pathname, key, owner]);
  return {
    blocker,
    newChat: (project?: Item) => {
      const token = crypto.randomUUID();
      pending.current = { token, project };
      void go('/', { state: { fresh: token } });
    },
    acceptedRoute: (id: string) => {
      if (destination.current === '/') void go('/c/' + id);
    },
    home: (force = false) => {
      pending.current = null;
      if (force || destination.current.startsWith('/c/')) void go('/', { replace: true });
    },
    returnPath: active.current ? '/c/' + active.current : '/',
  };
}
