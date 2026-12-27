import { useState } from 'react';
import { Link } from 'react-router';
import { Pin, ChevronDown, ChevronRight } from 'lucide-react';
import { ConversationMenu, type Actions } from './ConversationMenu';
import { useConversationList } from './useConversationList';
import type { Appearance } from '@/features/sidebar/preferences';

export type HistoryProps = {
  actions: Omit<Actions, 'feedback'>;
  project?: string;
  revision: number;
  selected?: string;
  visual: Appearance;
  close?: () => void;
};
export function History({ actions, revision, project, selected, visual, close }: HistoryProps) {
  const { rows, more, next, error, busy, retry } = useConversationList(revision, project);
  const [status, feedback] = useState('');
  return (
    <>
      {status && (
        <p role="status" className="p-2 text-sm">
          {status}
        </p>
      )}
      {error && (
        <p role="alert" className="p-2 text-sm">
          {error}{' '}
          <button className="underline" onClick={retry}>
            Repetir
          </button>
        </p>
      )}
      {(['pinned', 'recent'] as const).map((key) => {
        const pinned = key === 'pinned',
          chats = rows.filter((c) => c.pinned === pinned),
          open = visual.value[key];
        return chats.length ? (
          <section key={key}>
            <button
              className="nav-item mt-3 text-xs font-medium text-muted"
              aria-expanded={open}
              onClick={() => visual.patch({ [key]: !open })}
            >
              {pinned ? 'Fixadas' : 'Recentes'}
              {open ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
            </button>
            {open &&
              chats.map((c) => (
                <div
                  key={c.id}
                  className={
                    'group flex items-center gap-2 rounded-lg pr-1 pl-3 hover:bg-soft ' +
                    (c.id === selected ? 'bg-soft' : '')
                  }
                >
                  {pinned && <Pin className="shrink-0" size={14} />}
                  <Link
                    to={'/c/' + c.id}
                    className="flex h-11 min-w-0 flex-1 items-center text-sm md:h-[34px]"
                    aria-current={c.id === selected ? 'page' : undefined}
                    title={c.title}
                    onClick={close}
                  >
                    <span className="truncate">{c.title}</span>
                  </Link>
                  <ConversationMenu chat={c} actions={{ ...actions, feedback }} />
                </div>
              ))}
          </section>
        ) : null;
      })}
      {!busy && !error && !rows.length && (
        <p className="p-3 text-xs text-muted">Nenhuma conversa ainda.</p>
      )}
      {busy && (
        <p role="status" className="p-3 text-xs text-muted">
          Carregando histórico…
        </p>
      )}
      {more && (
        <button className="nav-item" disabled={busy} onClick={next}>
          Ver mais conversas
        </button>
      )}
    </>
  );
}
