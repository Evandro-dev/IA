import { z } from 'zod';
import * as Menu from '@radix-ui/react-dropdown-menu';
import { useState, useRef } from 'react';
import {
  Archive,
  ArchiveRestore,
  Check,
  ChevronRight,
  Ellipsis,
  FolderInput,
  Link2,
  Pin,
  PinOff,
  Pencil,
  Trash2,
} from 'lucide-react';
import { change, type Chat, explain } from '@shared/api';
import { field, primary, Dialog } from '@shared/Dialog';
import { Confirm } from '@shared/Confirm';
import type { Projects } from '@/features/projects/useProjects';

export type Actions = {
  csrf: string;
  projects: Projects;
  deleted: (id: string) => void;
  refresh: () => void;
  feedback: (s: string) => void;
};
export function ConversationMenu({ chat, actions }: { chat: Chat; actions: Actions }) {
  const [modal, show] = useState<'rename' | 'delete'>();
  const [moving, setMoving] = useState(false);
  const target = useRef<HTMLDivElement>(null);
  function back() {
    setMoving(false);
    target.current?.focus();
  }
  const [busy, wait] = useState(false);
  const [container, portal] = useState<HTMLDialogElement | null>(null);
  async function update(body?: unknown) {
    if (busy) return;
    wait(true);
    try {
      await change(
        body ? 'PATCH' : 'DELETE',
        '/conversations/' + chat.id,
        actions.csrf,
        z.unknown(),
        body,
      );
      show(undefined);
      if (body) actions.refresh();
      else {
        actions.deleted(chat.id);
        actions.feedback('Conversa excluída.');
        document.getElementById('new-chat')?.focus();
      }
    } catch (e) {
      show(undefined);
      actions.feedback(explain(e));
    } finally {
      wait(false);
    }
  }
  function move(project_id: string | null, title: string) {
    return (
      <Menu.Item
        key={project_id ?? 'none'}
        className="menu-item"
        onSelect={() => void update({ project_id })}
      >
        <span className="truncate">{title}</span>
        {chat.project_id === project_id && <Check size={15} />}
      </Menu.Item>
    );
  }
  return (
    <>
      <Menu.Root
        onOpenChange={(open) => {
          if (open) actions.feedback('');
          else setMoving(false);
        }}
      >
        <Menu.Trigger
          ref={(el) => {
            if (el) portal(el.closest('dialog'));
          }}
          aria-label={'Opções de ' + chat.title}
          className="grid size-11 shrink-0 place-items-center rounded-lg hover:bg-panel focus-visible:opacity-100 aria-expanded:opacity-100 md:size-8 pointer-fine:opacity-0 pointer-fine:group-hover:opacity-100 pointer-fine:group-focus-within:opacity-100"
        >
          <Ellipsis size={16} />
        </Menu.Trigger>
        <Menu.Portal container={container}>
          <Menu.Content className="menu-panel" sideOffset={4} collisionPadding={10} align="start">
            <Menu.Item className="menu-item" onSelect={() => void update({ pinned: !chat.pinned })}>
              {chat.pinned ? <PinOff size={16} /> : <Pin size={16} />}
              {chat.pinned ? 'Desafixar' : 'Fixar'}
            </Menu.Item>
            <Menu.Item className="menu-item" onSelect={() => show('rename')}>
              <Pencil size={16} />
              Renomear
            </Menu.Item>
            <Menu.Item
              className="menu-item"
              onSelect={() =>
                void navigator.clipboard.writeText(location.origin + '/c/' + chat.id).then(
                  () => actions.feedback('Link privado copiado.'),
                  () => actions.feedback('Não foi possível copiar o link.'),
                )
              }
            >
              <Link2 size={16} />
              Copiar link privado
            </Menu.Item>
            <Menu.Sub open={moving} onOpenChange={setMoving}>
              <Menu.SubTrigger ref={target} className="menu-item">
                <FolderInput size={16} />
                Mover para projeto
                <ChevronRight size={14} />
              </Menu.SubTrigger>
              <Menu.Portal container={container}>
                <Menu.SubContent
                  className="menu-panel max-w-64"
                  collisionPadding={8}
                  onEscapeKeyDown={(e) => {
                    e.preventDefault();
                    back();
                  }}
                >
                  <Menu.Item
                    className="menu-item md:hidden"
                    onSelect={(e) => {
                      e.preventDefault();
                      back();
                    }}
                  >
                    Voltar
                  </Menu.Item>
                  {move(null, 'Sem projeto')}
                  {actions.projects.items.map((p) => move(p.id, p.title))}
                  {actions.projects.more && (
                    <Menu.Item
                      className="menu-item"
                      onSelect={(e) => {
                        e.preventDefault();
                        actions.projects.moreItems();
                      }}
                    >
                      Ver mais
                    </Menu.Item>
                  )}
                </Menu.SubContent>
              </Menu.Portal>
            </Menu.Sub>
            <Menu.Item
              className="menu-item"
              onSelect={() => void update({ archived: !chat.archived })}
            >
              {chat.archived ? <ArchiveRestore size={16} /> : <Archive size={16} />}
              {chat.archived ? 'Desarquivar' : 'Arquivar'}
            </Menu.Item>
            <Menu.Separator className="my-1 border-t border-line" />
            <Menu.Item className="menu-item text-danger" onSelect={() => show('delete')}>
              <Trash2 size={16} />
              Excluir conversa
            </Menu.Item>
          </Menu.Content>
        </Menu.Portal>
      </Menu.Root>
      {modal === 'rename' && (
        <Dialog close={() => show(undefined)} title="Renomear conversa">
          <form
            className="grid gap-3"
            onSubmit={(e) => {
              e.preventDefault();
              const title = z.string().parse(new FormData(e.currentTarget).get('title')).trim();
              if (title) void update({ title });
            }}
          >
            <input
              data-initial-focus="true"
              className={field}
              aria-label="Título"
              required
              maxLength={120}
              name="title"
              defaultValue={chat.title}
            />
            <button disabled={busy} className={primary}>
              Salvar
            </button>
          </form>
        </Dialog>
      )}
      {modal === 'delete' && (
        <Confirm
          title="Excluir conversa?"
          detail={
            '“' +
            chat.title +
            '” perderá o histórico, as memórias e os arquivos exclusivos. Revise os arquivos na Biblioteca antes de excluir. Outros vínculos serão mantidos.'
          }
          action="Confirmar exclusão"
          close={() => show(undefined)}
          accept={() => void update()}
        />
      )}
    </>
  );
}
