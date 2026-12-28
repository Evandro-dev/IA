import { useRef, useState, type SubmitEvent } from 'react';
import { CancelDeletion } from '@/features/auth/CancelDeletion';
import { Link, useLocation } from 'react-router';
import { Pencil } from 'lucide-react';
import { change, explain, identity, type Session } from '@shared/api';
import { primary, field } from '@shared/Dialog';
import { SocialLogin } from '@/features/auth/Providers';
import { AuthDialog } from '@/features/auth/AuthDialog';
import { Password } from '@/features/auth/Fields';
import { useAccessOptions } from '@/features/auth/options';

export function Login({ onLogin, close }: { onLogin: (s: Session) => void; close: () => void }) {
  const { value: options, error: optionsError, reload } = useAccessOptions();
  const [error, setError] = useState('');
  const [identifier, identify] = useState('');
  const [busy, setBusy] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  async function submit(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy) return;
    setError('');
    if (!identifier) {
      const value = input.current?.value.trim();
      if (!value) {
        setError('Informe o e-mail ou usuário.');
        input.current?.focus();
        return;
      }
      identify(value);
      return;
    }
    setBusy(true);
    try {
      onLogin(
        await change('POST', '/auth/login', '', identity, {
          identifier,
          password: new FormData(e.currentTarget).get('password'),
        }),
      );
    } catch (err) {
      setError(explain(err));
    } finally {
      setBusy(false);
    }
  }
  const { hash } = useLocation();
  if (hash === '#cancel-deletion' || hash === '#deletion-pending')
    return <CancelDeletion providers={options?.providers ?? []} close={close} />;
  const mode = options?.registration_mode;
  return (
    <AuthDialog
      title={identifier ? 'Digite sua senha' : 'Entrar'}
      close={() => {
        if (!busy) close();
      }}
    >
      <form
        onSubmit={(e) => void submit(e)}
        aria-busy={busy}
        aria-describedby={error ? 'login-error' : undefined}
      >
        {hash === '#reactivated' && <p role="status">Exclusão cancelada. Entre novamente.</p>}
        {!identifier && (
          <SocialLogin
            setup={options?.provider_setup}
            consent={options}
            providers={options?.providers ?? []}
            fail={setError}
          />
        )}
        <label className={identifier ? 'sr-only' : ''}>
          E-mail ou usuário
          <input
            data-initial-focus="true"
            ref={input}
            className={field}
            name="username"
            autoComplete="username"
            autoCapitalize="none"
            spellCheck={false}
            required
            maxLength={254}
            readOnly={!!identifier}
            tabIndex={identifier ? -1 : 0}
          />
        </label>
        {identifier && (
          <>
            <button
              className="flex min-w-0 items-center justify-between gap-2 rounded-xl bg-soft px-4 py-2 text-left"
              type="button"
              aria-label={'Alterar e-mail ou usuário, ' + identifier}
              disabled={busy}
              onClick={() => {
                identify('');
                setError('');
              }}
            >
              <span className="min-w-0 wrap-anywhere">{identifier}</span>
              <Pencil size={15} className="shrink-0" aria-hidden />
            </button>
            <Password focus />
          </>
        )}
        {error && (
          <p role="alert" id="login-error" className="text-danger">
            {error}
          </p>
        )}
        <button className={primary + ' mt-2'} type="submit" disabled={busy}>
          {busy ? 'Entrando…' : identifier ? 'Acessar espaço de trabalho' : 'Continuar'}
        </button>
        <div className="flex flex-wrap items-center justify-center gap-x-5">
          {options?.recovery_enabled && (
            <Link to="/forgot-password" className="text-sm hover:underline">
              Esqueci minha senha
            </Link>
          )}
          {!identifier && (
            <Link to="/login#cancel-deletion" className="text-sm text-muted hover:underline">
              Cancelar exclusão
            </Link>
          )}
        </div>
        {optionsError && (
          <p role="alert" className="text-sm text-muted">
            Outras opções de acesso estão indisponíveis.{' '}
            <button type="button" className="underline" onClick={reload}>
              Tentar novamente
            </button>
          </p>
        )}
        {!identifier && mode === 'public' && (
          <p className="border-t border-line pt-3 text-center text-muted">
            Ainda não tem conta?{' '}
            <Link className="text-ink underline" to="/register">
              Criar conta
            </Link>
          </p>
        )}
      </form>
    </AuthDialog>
  );
}
