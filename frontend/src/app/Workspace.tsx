import { lazy, Suspense, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router';
import { ArrowLeft, LoaderCircle } from 'lucide-react';
import { History, type HistoryProps } from '@/features/conversations/History';
import type { AccountProps } from '@/features/account/Account';
import type { useChat } from '@/features/chat/useChat';
import type { Item } from '@shared/api';
import type { ModeControl } from '@/features/settings/useResponseMode';
import { primary } from '@shared/Dialog';

const Tasks = lazy(() => import('@/features/tasks/Tasks').then((m) => ({ default: m.Tasks })));
const Library = lazy(() =>
  import('@/features/library/Library').then((m) => ({ default: m.Library })),
);
const MemoryPanel = lazy(() =>
  import('@/features/memory/MemoryPanel').then((m) => ({ default: m.MemoryPanel })),
);
const Settings = lazy(() =>
  import('@/features/settings/Settings').then((m) => ({ default: m.Settings })),
);

interface Props extends AccountProps, HistoryProps {
  mode: ModeControl;
  chat: ReturnType<typeof useChat>;
  selectedProject?: Item;
  createIn: (p: Item) => void;
}
function ProjectMemory({ project, session }: { project: Item; session: AccountProps['session'] }) {
  const [opened, show] = useState(false);
  return (
    <details
      className="mt-6"
      onToggle={(event) => {
        if (event.currentTarget.open) show(true);
      }}
    >
      <summary>Memória do projeto</summary>
      {opened && (
        <Suspense fallback={<p role="status">Carregando memória…</p>}>
          <MemoryPanel session={session} project={project} />
        </Suspense>
      )}
    </details>
  );
}
export function Workspace({
  chat,
  mode,
  selectedProject,
  createIn,
  session,
  exit,
  update,
  ...history
}: Props) {
  const { pathname } = useLocation();
  const go = useNavigate();
  const context = chat.current ? (chat.current.project_id ?? undefined) : history.project;
  const tasks = pathname === '/tasks',
    library = pathname === '/library',
    project = pathname.startsWith('/projects/'),
    settings = pathname === '/settings' || pathname.startsWith('/settings/');
  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex min-h-14 items-center justify-between px-4 text-sm">
        <Link to={chat.returnPath} className="flex items-center gap-2 text-muted">
          <ArrowLeft size={16} />
          Voltar ao chat
        </Link>
        {chat.busy && (
          <span className="flex items-center gap-2 text-xs">
            <LoaderCircle size={16} className="motion-safe:animate-spin" />
            Resposta em andamento
          </span>
        )}
      </div>
      <div className="min-h-0 flex-1 overflow-auto">
        <div
          className={
            'mx-auto px-4 pb-12 sm:px-6 ' +
            (settings ? 'max-w-5xl pt-2 md:pt-6' : 'max-w-4xl pt-5 md:pt-12')
          }
        >
          <Suspense fallback={<p role="status">Carregando…</p>}>
            {settings ? (
              <Settings
                {...{ session, exit, update, mode }}
                visual={history.visual}
                section={pathname.split('/')[2] || 'general'}
              />
            ) : tasks ? (
              <>
                <h1 className="mb-5 text-2xl font-semibold">Tarefas</h1>
                <Tasks
                  session={session}
                  project={selectedProject}
                  projects={history.actions.projects}
                />
              </>
            ) : library ? (
              <>
                <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
                  <h1 className="text-2xl font-semibold">Biblioteca</h1>
                  <Link to="/settings/storage" className="text-sm underline">
                    Armazenamento
                  </Link>
                </div>
                <p className="mb-4 rounded-xl bg-sidebar p-4 text-sm">
                  Destino · {chat.current?.title ?? 'Novo chat'} · O arquivo só será enviado junto à
                  mensagem.
                </p>
                <Library
                  session={session}
                  projectId={context}
                  attach={
                    chat.busy || chat.invalid || chat.loading
                      ? undefined
                      : (f) => {
                          chat.attach(f);
                          void go(chat.returnPath);
                        }
                  }
                />
              </>
            ) : project && selectedProject ? (
              <>
                <h1 className="mb-5 text-2xl font-semibold wrap-anywhere">
                  {selectedProject.title}
                </h1>
                <button className={primary} onClick={() => createIn(selectedProject)}>
                  Novo chat aqui
                </button>
                <ProjectMemory
                  key={selectedProject.id}
                  session={session}
                  project={selectedProject}
                />
                <History {...history} project={selectedProject.id} />
              </>
            ) : project && history.actions.projects.detailError ? (
              <p role="alert">
                {history.actions.projects.detailError}{' '}
                <button className="underline" onClick={history.actions.projects.retry}>
                  Recarregar projeto
                </button>
              </p>
            ) : (
              <p role="status">{project ? 'Buscando projeto…' : 'Página indisponível.'}</p>
            )}
          </Suspense>
        </div>
      </div>
    </div>
  );
}
