import { lazy, Suspense } from 'react';
import type { ModeControl } from '../settings/useResponseMode';
import type { Session, Capabilities } from '@shared/api';
import { Composer } from './Composer';
import type { useChat } from './useChat';
const Messages = lazy(() => import('./Messages').then((m) => ({ default: m.Messages })));
export function ChatPane({
  chat,
  session,
  caps,
  error,
  mode,
  reset,
  capabilitiesError,
  reloadCapabilities,
}: {
  chat: ReturnType<typeof useChat>;
  session: Session | null;
  caps?: Capabilities;
  error: string;
  mode: ModeControl;
  reset: () => void;
  capabilitiesError: string;
  reloadCapabilities: () => void;
}) {
  const empty = !chat.rows.length && !chat.busy;
  return (
    <>
      {!empty && (
        <Suspense fallback={<p className="flex-1 text-center">Carregando...</p>}>
          <Messages
            rows={chat.rows}
            live={chat.live}
            older={chat.older && !chat.busy && !chat.loading ? chat.loadOlder : undefined}
          />
        </Suspense>
      )}
      <section
        className={
          'shrink-0 px-3 pb-3 sm:px-6 ' +
          (empty ? 'flex min-h-0 flex-1 flex-col justify-center overflow-y-auto sm:pb-[10vh]' : '')
        }
      >
        {empty && !chat.loading && !chat.invalid && (
          <h1
            id="main-title"
            className="mb-7 text-center text-2xl font-semibold tracking-tight sm:text-3xl"
          >
            Como posso te ajudar hoje?
          </h1>
        )}
        {(chat.error || error || mode.error) && (
          <p role="alert" className="mb-3 text-center text-sm text-danger">
            {chat.error || error || mode.error}
          </p>
        )}
        {capabilitiesError && (
          <p role="alert" className="mb-3 text-center text-sm text-danger">
            {capabilitiesError}{' '}
            <button className="underline" type="button" onClick={reloadCapabilities}>
              Recarregar recursos do chat
            </button>
          </p>
        )}
        {chat.loading && (
          <p role="status" className="text-center text-sm">
            Carregando histórico…
          </p>
        )}
        {chat.current?.state === 'running' && (
          <p role="status" className="text-center">
            Execução em andamento…
          </p>
        )}
        {chat.invalid ? (
          <div className="flex flex-wrap justify-center gap-4">
            {chat.retryHistory && (
              <button className="underline" onClick={chat.retryHistory}>
                Recarregar conversa
              </button>
            )}
            <button className="underline" onClick={reset}>
              Iniciar novo chat
            </button>
          </div>
        ) : (
          <Composer
            key={chat.draft}
            caps={caps}
            waiting={!!session && (chat.loading || chat.current?.state === 'running' || !caps)}
            reuse={chat.reuse}
            unselect={chat.unselect}
            busy={chat.busy}
            submit={chat.submit}
            cancel={chat.cancel}
            modeControl={mode}
          />
        )}
        <p className="mt-3 text-center text-xs text-muted">
          {caps?.provider === 'mock'
            ? 'Mock local · Respostas simuladas, sem créditos'
            : caps && !caps.enabled
              ? 'OpenAI desativada · Tarefas locais disponíveis no menu'
              : session
                ? 'Confira informações importantes antes de usá-las.'
                : 'Entre para enviar mensagens e acessar suas tarefas.'}
        </p>
      </section>
      <footer className="bg-soft px-3 py-1.5 text-center text-xs text-muted">
        Assistente em IA © {new Date().getFullYear()}
      </footer>
    </>
  );
}
