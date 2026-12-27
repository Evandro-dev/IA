import { useEffect, useState, type ReactNode } from 'react';
import { NavLink, useNavigate, useLocation } from 'react-router';
import { ProfileMenu } from './ProfileMenu';
import * as Tip from '@radix-ui/react-tooltip';
import {
  ChevronDown,
  ChevronRight,
  Folder,
  History as Clock,
  Library,
  ListChecks,
  PanelLeftClose,
  PanelLeftOpen,
  Plus,
  Search,
  SquarePen,
  type LucideIcon,
} from 'lucide-react';
import { Dialog, icon, primary, field } from '@shared/Dialog';
import { change, item, explain, type Session } from '@shared/api';
import { History, type HistoryProps } from '@/features/conversations/History';

type Props = HistoryProps & {
  session: Session;
  logout: () => void;
  search: () => void;
  newChat: () => void;
  drawer: boolean;
  toggle: () => void;
  close: () => void;
  expand: () => void;
};
function Tool({ label, children }: { label: string; children: ReactNode }) {
  return (
    <Tip.Root>
      <Tip.Trigger asChild>{children}</Tip.Trigger>
      <Tip.Portal>
        <Tip.Content
          side="right"
          sideOffset={6}
          className="z-50 rounded-lg bg-accent px-3 py-1.5 text-xs text-inverse"
        >
          {label}
        </Tip.Content>
      </Tip.Portal>
    </Tip.Root>
  );
}
export function Sidebar(props: Props) {
  const { session, visual, toggle, close, drawer, actions, search, newChat, expand } = props;
  const { projects, csrf } = actions;
  const [creating, show] = useState(false),
    [error, fail] = useState(''),
    [busy, wait] = useState(false);
  const go = useNavigate();
  const { pathname } = useLocation();
  const [wide, setWide] = useState(false);
  useEffect(() => {
    setWide(false);
  }, [visual.tablet, visual.narrow, visual.mobile]);
  function resize() {
    if (visual.narrow) toggle();
    else if (visual.tablet) setWide(!wide);
    else visual.patch({ collapsed: !visual.value.collapsed });
  }
  const compact = !drawer && (visual.tablet ? !wide : visual.value.collapsed);
  async function create(title: string) {
    if (!title) {
      fail('Informe o nome do projeto.');
      return;
    }
    wait(true);
    try {
      const made = await change('POST', '/projects', csrf, item, { title });
      projects.refresh();
      show(false);
      close();
      void go('/projects/' + made.id);
    } catch (e) {
      fail(explain(e));
    } finally {
      wait(false);
    }
  }
  function nav(label: string, Icon: LucideIcon, fn: () => void, key?: string) {
    const button = (
      <button
        aria-current={
          pathname ===
          ({ Tarefas: '/tasks', Biblioteca: '/library' } as Record<string, string>)[label]
            ? 'page'
            : undefined
        }
        aria-label={compact ? label : undefined}
        aria-keyshortcuts={key ? 'Control+k Meta+k' : undefined}
        className={compact ? icon + ' aria-[current=page]:bg-soft' : 'nav-item'}
        id={label === 'Novo chat' ? 'new-chat' : undefined}
        onClick={fn}
      >
        <Icon size={18} />
        {!compact && (
          <>
            {label}
            {key && (
              <kbd className="ml-auto hidden rounded-md border border-line bg-panel px-1.5 py-0.5 text-xs text-muted lg:inline">
                {key}
              </kbd>
            )}
          </>
        )}
      </button>
    );
    return compact ? <Tool label={label}>{button}</Tool> : button;
  }
  const contents = (
    <div
      className={'flex h-full min-h-0 flex-col bg-sidebar ' + (compact ? 'items-center' : 'px-2.5')}
    >
      {!drawer && (
        <div
          className={'flex h-14 shrink-0 items-center ' + (compact ? '' : 'justify-between pl-3')}
        >
          {!compact && (
            <span className="grid size-8 place-items-center rounded-[10px] bg-accent text-lg font-semibold tracking-tight text-inverse">
              IA
            </span>
          )}
          <Tool label={compact ? 'Expandir barra lateral' : 'Recolher barra lateral'}>
            <button
              aria-label={compact ? 'Expandir barra lateral' : 'Recolher barra lateral'}
              className={icon}
              onClick={resize}
            >
              {compact ? <PanelLeftOpen size={19} /> : <PanelLeftClose size={19} />}
            </button>
          </Tool>
        </div>
      )}
      <div
        className={
          'min-h-0 flex-1 overflow-y-auto overscroll-contain ' +
          (compact ? 'flex flex-col items-center gap-1' : 'w-full')
        }
      >
        <div
          className={
            'pt-2 ' +
            (compact
              ? 'flex flex-col items-center gap-1'
              : 'bg-sidebar [@media(min-height:520px)]:sticky [@media(min-height:520px)]:top-0 z-10')
          }
        >
          {nav('Novo chat', SquarePen, () => {
            close();
            newChat();
          })}
          {nav(
            'Pesquisar conversas',
            Search,
            () => {
              close();
              search();
            },
            'Ctrl K',
          )}
          {nav('Tarefas', ListChecks, () => {
            close();
            void go('/tasks');
          })}
          {nav('Biblioteca', Library, () => {
            close();
            void go('/library');
          })}
        </div>
        {compact ? (
          <>
            {nav('Projetos', Folder, () => {
              visual.patch({ projects: true });
              expand();
              if (visual.tablet && !visual.narrow) setWide(true);
            })}
            {nav('Histórico', Clock, () => {
              visual.patch({ recent: true, pinned: true });
              expand();
              if (visual.tablet && !visual.narrow) setWide(true);
            })}
          </>
        ) : (
          <>
            <div className="mt-4 flex items-center">
              <button
                className="nav-item flex-1 text-xs font-medium text-muted"
                aria-expanded={visual.value.projects}
                onClick={() => visual.patch({ projects: !visual.value.projects })}
              >
                Projetos
                {visual.value.projects ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
              </button>
              <button
                className={icon}
                aria-label="Criar projeto"
                onClick={() => {
                  fail('');
                  show(true);
                }}
              >
                <Plus size={17} />
              </button>
            </div>
            {visual.value.projects && (
              <>
                {projects.items.map((p) => (
                  <NavLink className="nav-item" to={'/projects/' + p.id} key={p.id} onClick={close}>
                    <Folder size={17} className="shrink-0" />
                    <span className="truncate">{p.title}</span>
                  </NavLink>
                ))}
                {projects.error && (
                  <button onClick={projects.refresh} className="nav-item">
                    Recarregar projetos
                  </button>
                )}
                {projects.more && (
                  <button className="nav-item" onClick={projects.moreItems}>
                    Ver mais projetos
                  </button>
                )}
              </>
            )}
            <History {...props} />
          </>
        )}
      </div>
      <ProfileMenu session={session} compact={compact} logout={props.logout} close={close} />
    </div>
  );
  return (
    <Tip.Provider delayDuration={350}>
      {drawer ? (
        <Dialog title="IA" side="left" close={close}>
          {contents}
        </Dialog>
      ) : (
        !visual.mobile && (
          <aside
            aria-label="Navegação"
            className={
              'h-full shrink-0 motion-safe:transition-[width] motion-safe:duration-[180ms] ' +
              (compact ? 'w-14' : 'w-[280px]')
            }
          >
            {contents}
          </aside>
        )
      )}
      {creating && (
        <Dialog title="Criar projeto" close={() => show(false)}>
          <form
            className="grid gap-4"
            onSubmit={(e) => {
              e.preventDefault();
              void create((new FormData(e.currentTarget).get('title') as string).trim());
            }}
          >
            <label>
              Nome do projeto
              <input
                data-initial-focus="true"
                required
                name="title"
                maxLength={120}
                className={field}
              />
            </label>
            {error && <p role="alert">{error}</p>}
            <button className={primary} disabled={busy}>
              Criar projeto
            </button>
          </form>
        </Dialog>
      )}
    </Tip.Provider>
  );
}
