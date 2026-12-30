import { Link } from 'react-router';
import { Menu, SquarePen, Brain } from 'lucide-react';
import type { Item, Session } from '@shared/api';
import { icon, primary } from '@shared/Dialog';
interface Props {
  session: Session | null;
  project?: Item;
  title?: string;
  mobile: boolean;
  loading: boolean;
  openDrawer: () => void;
  openMemory: () => void;
  openLogin: () => void;
  newChat: () => void;
}

export function ChatHeader({
  session,
  project,
  title,
  mobile,
  loading,
  openDrawer,
  openMemory,
  openLogin,
  newChat,
}: Props) {
  const name = session?.display_name || 'Minha conta';
  return (
    <header className="flex min-h-14 items-center gap-2 px-3 text-sm sm:px-5">
      {(!session || mobile) && (
        <>
          <button
            aria-label="Conversas e tarefas"
            className={icon}
            onClick={session ? openDrawer : openLogin}
          >
            <Menu size={20} />
          </button>
          <button aria-label="Nova conversa" className={icon} onClick={newChat}>
            <SquarePen size={18} />
          </button>
        </>
      )}
      {project && (
        <Link className="max-w-36 truncate text-muted" to={'/projects/' + project.id}>
          {project.title} /
        </Link>
      )}
      <span className="flex-1 truncate font-medium">{title ?? 'IA'}</span>
      {session ? (
        <>
          {mobile && <span className="max-w-20 truncate text-xs text-muted">{name}</span>}
          <button aria-label="Memória" title="Memória" className={icon} onClick={openMemory}>
            <Brain size={18} />
          </button>
        </>
      ) : (
        <button disabled={loading} className={primary} onClick={openLogin}>
          Entrar
        </button>
      )}
    </header>
  );
}
