import { SocialLogin } from '@/features/auth/Providers';
import { useState, type SubmitEvent } from 'react';
import { Link } from 'react-router';
import { change, explain, identity, type Session } from '@shared/api';
import { Dialog, primary, field } from '@shared/Dialog';
import { Password } from '@/features/auth/Fields';
import { useOptions } from '@/features/auth/options';

export function Login({ onLogin, close }: { onLogin: (s: Session) => void; close: () => void }) {
  const options = useOptions();
  const [error, setError] = useState('');
  const [identifier, identify] = useState('');
  const [busy, setBusy] = useState(false);
  async function submit(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    if (busy) return;
    if (!identifier) {
      const input = form.get('username');
      const value = typeof input === 'string' ? input.trim() : '';
      if (!value) {
        setError('Informe o e-mail ou usuário.');
        return;
      }
      identify(value);
      setError('');
      return;
    }
    setBusy(true);
    try {
      onLogin(
        await change('POST', '/auth/login', '', identity, {
          identifier,
          password: form.get('password'),
        }),
      );
    } catch (err) {
      setError(explain(err));
    } finally {
      setBusy(false);
    }
  }
  return (
    <Dialog title="Entrar" close={close}>
      <form className="mx-auto grid max-w-sm gap-4 py-4" onSubmit={(e) => void submit(e)}>
        {!identifier && <SocialLogin providers={options?.providers ?? []} fail={setError} />}
        <label>
          E-mail ou usuário
          <input
            className={field}
            name="username"
            autoComplete="username"
            required
            maxLength={254}
            readOnly={!!identifier}
          />
        </label>
        {identifier && (
          <>
            <button
              className="justify-self-start text-sm underline"
              type="button"
              disabled={busy}
              onClick={() => {
                identify('');
                setError('');
              }}
            >
              Alterar e-mail ou usuário
            </button>
            <Password />
          </>
        )}
        {options?.recovery_enabled && (
          <Link to="/forgot-password" className="text-sm underline">
            Esqueci minha senha
          </Link>
        )}
        {error && (
          <p role="alert" className="text-danger">
            {error}
          </p>
        )}
        <button className={primary} type="submit" disabled={busy}>
          {busy ? 'Entrando…' : identifier ? 'Acessar espaço de trabalho' : 'Continuar'}
        </button>
        {options?.registration_mode === 'public' && (
          <Link className="text-center text-sm underline" to="/register">
            Criar conta
          </Link>
        )}
        {options?.registration_mode === 'invite' && (
          <Link className="text-center text-sm underline" to="/register">
            Criar conta com convite
          </Link>
        )}
      </form>
    </Dialog>
  );
}
