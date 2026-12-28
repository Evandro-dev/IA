import { useLayoutEffect, useRef, type KeyboardEventHandler, type ReactNode } from 'react';
import { X } from 'lucide-react';
export const icon =
  'inline-flex size-10 shrink-0 items-center justify-center rounded-full hover:bg-soft disabled:opacity-40 focus-visible:outline-2';
export const primary =
  'inline-flex min-h-10 items-center justify-center gap-2 rounded-full bg-accent px-5 text-sm font-medium text-inverse disabled:opacity-45';
export const field = 'w-full rounded-xl border border-control bg-canvas px-3 py-2 text-base';
export function Dialog({
  title,
  close,
  children,
  side,
  onKeyDown,
  showcase,
  brand,
}: {
  title: string;
  close: () => void;
  children: ReactNode;
  showcase?: ReactNode;
  brand?: ReactNode;
  side?: 'left' | 'right';
  onKeyDown?: KeyboardEventHandler<HTMLDialogElement>;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useLayoutEffect(() => {
    const node = ref.current;
    node?.showModal();
    node?.querySelector<HTMLElement>('[data-initial-focus="true"]')?.focus();
    return () => node?.close();
  }, []);
  const auth = Boolean(showcase);
  useLayoutEffect(() => {
    if (!auth) return;
    const panel = ref.current?.querySelector('.auth-content');
    const first =
      panel?.querySelector<HTMLElement>('[data-initial-focus="true"]:not([readonly])') ??
      panel?.querySelector<HTMLElement>('input:not([readonly]):not(:disabled)') ??
      panel?.querySelector<HTMLElement>('button[type=submit], form button:not(:disabled), a') ??
      panel?.querySelector('h2');
    first?.focus();
  }, [title, auth]);
  const dismiss = (
    <button
      className={icon + (showcase ? ' min-h-11 min-w-11' : '')}
      aria-label="Fechar"
      type="button"
      onClick={close}
    >
      <X size={20} />
    </button>
  );
  return (
    <dialog
      ref={ref}
      onCancel={(event) => {
        event.preventDefault();
        close();
      }}
      onKeyDown={onKeyDown}
      aria-label={title}
      className={
        showcase
          ? 'auth-window'
          : 'overflow-auto border border-line bg-panel p-5 text-ink shadow-xl backdrop:bg-black/30 ' +
            (side === 'left'
              ? 'mr-auto flex h-dvh max-h-dvh w-[min(92vw,20rem)] flex-col !bg-sidebar !p-0 [&>div:first-child]:mb-0 [&>div:first-child]:h-14 [&>div:first-child]:shrink-0 [&>div:first-child]:px-5 [&>div:last-child]:min-h-0'
              : side === 'right'
                ? 'ml-auto h-dvh max-h-dvh w-[min(98vw,50rem)]'
                : 'm-auto max-h-[85dvh] w-[min(95vw,38rem)] rounded-3xl')
      }
    >
      {showcase ? (
        <>
          {showcase}
          <div className="auth-content">
            <div className="absolute top-2 right-2 sm:top-4 sm:right-4">{dismiss}</div>
            <div className="mx-auto my-auto w-full max-w-sm min-w-0">
              {brand}
              <h2
                tabIndex={-1}
                className="mb-4 text-center text-2xl font-semibold tracking-tight text-balance sm:text-[1.75rem]"
              >
                {title}
              </h2>
              {children}
            </div>
          </div>
        </>
      ) : (
        <>
          <div className="mb-4 flex items-center justify-between gap-4">
            <h2 className="min-w-0 truncate text-lg font-semibold">{title}</h2>
            {dismiss}
          </div>
          {children}
        </>
      )}
    </dialog>
  );
}
