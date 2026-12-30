import { lazy, Suspense, useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router';
import { z } from 'zod';
import { ChatHeader } from './ChatHeader';
import { WorkspaceBoundary } from './ScreenFailure';
import { Menu } from 'lucide-react';
import { change, capabilities, explain, type Item } from '@shared/api';
import { useResource } from '@shared/hooks/useResource';
import { icon, Dialog } from '@shared/Dialog';
import { Confirm } from '@shared/Confirm';
import { useProofVersion, clearProof } from '@/features/auth/proof';
import { useSession } from '@/features/auth/useSession';
import { useChat } from '@/features/chat/useChat';
import { ChatPane } from '@/features/chat/ChatPane';
import { useResponseMode } from '@/features/settings/useResponseMode';
import { useVisual } from '@/features/sidebar/preferences';
import { useProjects } from '@/features/projects/useProjects';
const ProviderReturn = lazy(() =>
  import('@/features/auth/ProviderReturn').then((m) => ({ default: m.ProviderReturn })),
);
const Login = lazy(() => import('./Login').then((m) => ({ default: m.Login })));
const Workspace = lazy(() => import('./Workspace').then((m) => ({ default: m.Workspace })));
const Sidebar = lazy(() =>
  import('@/features/sidebar/Sidebar').then((m) => ({ default: m.Sidebar })),
);
const Search = lazy(() =>
  import('@/features/conversations/Search').then((m) => ({ default: m.Search })),
);
const Memory = lazy(() =>
  import('@/features/memory/MemoryPanel').then((m) => ({ default: m.MemoryPanel })),
);
const Access = lazy(() => import('@/features/auth/Access').then((m) => ({ default: m.Access })));

export function App() {
  const { session, state, update, retry } = useSession();
  const { pathname, hash } = useLocation();
  const returning =
    pathname === '/login' &&
    [
      '#provider-confirm',
      '#provider-error',
      '#provider-login',
      '#provider-username',
      '#provider-sessions',
      '#deletion-confirm',
      '#cancel-confirm',
    ].includes(hash);
  const go = useNavigate();
  const available = useResource(session ? '/capabilities' : null, capabilities);
  const caps = available.value;
  const [error, fail] = useState('');
  const [drawer, show] = useState(false),
    [search, find] = useState(false),
    [memory, remember] = useState(false);
  const [promptLogin, prompt] = useState(false);
  const visual = useVisual(session?.id);
  const proofVersion = useProofVersion();
  useEffect(() => {
    show(false);
  }, [visual.tablet, visual.narrow, visual.mobile]);
  useEffect(() => {
    if (pathname !== '/verify') clearProof();
  }, [pathname]);
  const mode = useResponseMode(session);
  const chat = useChat(session, caps, () => prompt(true));
  const project = chat.project;
  const pathId = pathname.startsWith('/projects/') ? pathname.slice(10) : undefined;
  const projectId = pathId ?? (chat.current ? (chat.current.project_id ?? undefined) : project?.id);
  const projects = useProjects(!!session, projectId);
  const access = ['/register', '/verify', '/forgot-password', '/reset-password'].includes(pathname);
  const workspace = !(
    pathname === '/' ||
    pathname.startsWith('/c/') ||
    access ||
    pathname === '/login'
  );
  const login =
    !returning && !session && !access && (promptLogin || pathname !== '/') && state === 'ready';
  const actions = {
    projects,
    csrf: session?.csrf ?? '',
    deleted: chat.deleted,
    refresh: chat.refresh,
  };
  const history = { actions, visual, revision: chat.revision, selected: chat.current?.id };
  useEffect(() => {
    if (!session) return;
    const key = (e: KeyboardEvent) => {
      if (
        e.isComposing ||
        e.altKey ||
        e.shiftKey ||
        !(e.ctrlKey || e.metaKey) ||
        e.key.toLowerCase() !== 'k' ||
        document.querySelector('dialog[open]')
      )
        return;
      e.preventDefault();
      find(true);
    };
    window.addEventListener('keydown', key);
    return () => window.removeEventListener('keydown', key);
  }, [session]);
  function exit() {
    chat.logout();
    update(null);
    show(false);
    find(false);
    remember(false);
    fail('');
  }
  async function logout() {
    if (!session) return;
    try {
      await change('DELETE', '/auth/session', session.csrf, z.unknown());
      exit();
    } catch (e) {
      fail(explain(e));
    }
  }
  function reset(p?: Item) {
    fail('');
    chat.newChat(p);
  }
  function close() {
    prompt(false);
    if (access || login) void go('/', { replace: true });
  }
  return (
    <main className="flex h-dvh overflow-hidden bg-canvas text-ink">
      {session && (
        <Suspense fallback={null}>
          <Sidebar
            {...history}
            session={session}
            drawer={drawer}
            close={() => show(false)}
            toggle={() => show(!drawer)}
            expand={() => (visual.narrow ? show(true) : visual.patch({ collapsed: false }))}
            search={() => find(true)}
            logout={() => void logout()}
            newChat={() => reset()}
          />
        </Suspense>
      )}
      <div className="flex min-w-0 flex-1 flex-col">
        {state === 'offline' && (
          <div role="alert" className="bg-soft p-2 text-center text-sm">
            Sessão indisponível.{' '}
            <button className="underline" onClick={retry}>
              Tentar novamente
            </button>
          </div>
        )}
        {session && visual.mobile && workspace && (
          <button
            className={icon + ' ml-3'}
            aria-label="Conversas e tarefas"
            onClick={() => show(true)}
          >
            <Menu size={20} />
          </button>
        )}
        <div className={workspace && session ? 'hidden' : 'flex min-h-0 flex-1 flex-col'}>
          <ChatHeader
            session={session}
            project={pathId ? undefined : projects.current}
            title={chat.current?.title}
            mobile={visual.mobile}
            loading={state === 'loading'}
            openDrawer={() => show(true)}
            openLogin={() => prompt(true)}
            openMemory={() => remember(true)}
            newChat={() => reset()}
          />
          <ChatPane
            {...{ chat, session, caps, error }}
            mode={mode}
            reset={() => reset()}
            capabilitiesError={available.error}
            reloadCapabilities={available.reload}
          />
        </div>
        {workspace && session && (
          <WorkspaceBoundary pathname={pathname} returnPath={chat.returnPath}>
            <Suspense fallback={<p role="status">Carregando…</p>}>
              <Workspace
                {...history}
                session={session}
                update={update}
                exit={exit}
                chat={chat}
                mode={mode}
                selectedProject={projects.current}
                project={project?.id}
                createIn={reset}
              />
            </Suspense>
          </WorkspaceBoundary>
        )}
      </div>
      <Suspense fallback={<p role="status">Carregando acesso…</p>}>
        {returning && state === 'ready' && (
          <ProviderReturn
            key={hash}
            hash={hash}
            session={session}
            update={update}
            failed={hash === '#provider-error'}
          />
        )}
        {login && (
          <Login
            close={close}
            onLogin={(s) => {
              prompt(false);
              update(s);
              if (pathname === '/login') void go('/', { replace: true });
            }}
          />
        )}
      </Suspense>
      <Suspense fallback={null}>
        {access && (
          <Access
            key={pathname + hash + proofVersion}
            session={session}
            update={(s) => (s ? update(s) : exit())}
            close={close}
          />
        )}
        {search && session && (
          <Search projects={projects} revision={chat.revision} close={() => find(false)} />
        )}
        {memory && session && (
          <Dialog title="Memória" close={() => remember(false)}>
            <Memory session={session} current={chat.current} project={projects.current} />
          </Dialog>
        )}
      </Suspense>
      {chat.blocker.state === 'blocked' && (
        <Confirm
          title="Interromper a resposta?"
          detail="Trocar de conversa interrompe o envio em andamento."
          close={chat.blocker.reset}
          action="Interromper e abrir"
          accept={chat.blocker.proceed}
        />
      )}
    </main>
  );
}
