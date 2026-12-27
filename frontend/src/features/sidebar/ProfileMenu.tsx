import { useState } from 'react';
import { useNavigate } from 'react-router';
import * as Menu from '@radix-ui/react-dropdown-menu';
import { Settings, LogOut, ChevronsUpDown } from 'lucide-react';
import type { Session } from '@shared/api';
export function ProfileMenu({
  session,
  compact,
  logout,
  close,
}: {
  session: Session;
  logout: () => void;
  close: () => void;
  compact: boolean;
}) {
  const name = session.display_name || 'Minha conta';
  const go = useNavigate();
  const [container, portal] = useState<HTMLDialogElement | null>(null);
  return (
    <Menu.Root>
      <Menu.Trigger
        ref={(el) => {
          if (el) portal(el.closest('dialog'));
        }}
        className="flex min-h-14 w-full shrink-0 items-center gap-3 rounded-xl px-3 text-sm hover:bg-soft"
        aria-label={'Perfil de ' + name}
      >
        <span
          aria-hidden="true"
          className="grid size-8 shrink-0 place-items-center rounded-full bg-accent text-xs font-medium text-inverse before:content-[attr(data-initials)]"
          data-initials={name
            .split(/\s+/)
            .slice(0, 2)
            .map((s) => Array.from(s)[0])
            .join('')
            .toUpperCase()}
        />
        {!compact && (
          <>
            <span className="flex-1 truncate text-left">{name}</span>
            <ChevronsUpDown size={16} />
          </>
        )}
      </Menu.Trigger>
      <Menu.Portal container={container}>
        <Menu.Content side="top" align="start" collisionPadding={10} className="menu-panel">
          <Menu.Label className="max-w-52 truncate px-3 py-2 text-xs text-muted">{name}</Menu.Label>
          <Menu.Item
            className="menu-item"
            onSelect={() => {
              close();
              void go('/settings');
            }}
          >
            <Settings size={17} />
            Configurações
          </Menu.Item>
          <Menu.Item
            className="menu-item"
            onSelect={() => {
              close();
              logout();
            }}
          >
            <LogOut size={17} />
            Sair
          </Menu.Item>
        </Menu.Content>
      </Menu.Portal>
    </Menu.Root>
  );
}
