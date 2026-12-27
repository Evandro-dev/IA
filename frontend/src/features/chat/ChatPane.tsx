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
}: {
  chat: ReturnType<typeof useChat>;
  session: Session | null;
  caps?: Capabilities;
  error: string;
  mode: ModeControl;
  reset: () => void;
}) {
  const empty = !chat.rows.length && !chat.live;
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
        {empty && (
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
          <button className="mx-auto underline" onClick={reset}>
            Iniciar novo chat
          </button>
        ) : (
          <Composer
            key={chat.draft}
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
