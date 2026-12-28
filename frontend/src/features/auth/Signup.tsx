import { useState, type SubmitEvent } from 'react';
import { Link } from 'react-router';
import { change, explain } from '@shared/api';
import { AuthDialog } from './AuthDialog';
import { useCooldown } from './useCooldown';
import { field, primary } from '@shared/Dialog';
import { Password, validateLength } from './Fields';
import { SocialLogin } from './Providers';
import { notice } from './contracts';

type Props = {
  social: boolean;
  providers: string[];
  setup: boolean;
  close: () => void;
  version: string;
  documents: { terms: string; privacy: string };
};
export function Signup({ social, setup, providers, close, version, documents }: Props) {
  const [email, setEmail] = useState('');
  const [status, done] = useState('');
  const [error, fail] = useState('');
  const [busy, setBusy] = useState(false);
  const [wait, tick] = useCooldown();
  async function submit(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy || wait) return;
    const data = new FormData(e.currentTarget);
    setBusy(true);
    fail('');
    try {
      const password = data.get('password');
      if (!status && !social) validateLength(password ?? undefined);
      const result = await change(
        'POST',
        status
          ? '/auth/verification/resend'
          : social
            ? '/auth/social/registration'
            : '/auth/registration/start',
        '',
        notice,
        status
          ? { email }
          : {
              email,
              ...(social ? {} : { password }),
              full_name: data.get('full_name'),
              accept_terms: data.has('terms'),
              read_privacy: data.has('privacy'),
              version,
            },
      );
      done(result.message);
      tick(60);
    } catch (e) {
      fail(explain(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <AuthDialog
      title={status ? 'Verifique seu e-mail' : 'Criar conta'}
      close={() => {
        if (!busy) close();
      }}
    >
      <form
        aria-busy={busy}
        aria-describedby={error ? 'signup-error' : undefined}
        onSubmit={(e) => void submit(e)}
      >
        {status ? (
          <div role="status">
            <p>{status}</p>
            <p className="mt-3 text-muted">
              Confira também a pasta de spam antes de pedir outro link.
            </p>
          </div>
        ) : (
          <>
            {social ? (
              <p>
                Confirme seu e-mail para criar uma conta sem senha local. Para entrar depois, use o
                mesmo provedor.
              </p>
            ) : (
              <SocialLogin setup={setup} providers={providers} fail={fail} action="register" />
            )}
            <label>
              Nome completo
              <input
                className={field}
                data-initial-focus="true"
                autoComplete="name"
                name="full_name"
                required
                maxLength={120}
              />
            </label>
            <label>
              E-mail
              <input
                className={field}
                type="email"
                name="email"
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                maxLength={254}
              />
            </label>
            {!social && (
              <>
                <Password fresh />
                <p className="text-xs text-muted">
                  Use de 15 a 256 caracteres. Espaços fazem parte da senha.
                </p>
              </>
            )}
            <details>
              <summary>Documentos do piloto local</summary>
              <p className="my-3">{documents.terms}</p>
              <p>{documents.privacy}</p>
            </details>
            <label>
              <input type="checkbox" name="terms" required /> Aceito os termos do piloto.
            </label>
            <label>
              <input type="checkbox" name="privacy" required /> Li o aviso de privacidade.
            </label>
          </>
        )}
        {error && (
          <p role="alert" id="signup-error" className="text-danger">
            {error}
          </p>
        )}
        <button disabled={busy || !!wait} className={primary}>
          {busy
            ? 'Enviando…'
            : wait
              ? 'Reenviar em ' + wait + ' s'
              : status
                ? 'Reenviar link'
                : 'Criar conta'}
        </button>
        {social && !status && (
          <Link className="text-center underline" to="/register" replace>
            Recomeçar o cadastro
          </Link>
        )}
        {status && !social && (
          <button
            type="button"
            disabled={busy}
            onClick={() => {
              done('');
              tick(0);
              fail('');
            }}
          >
            Alterar e-mail
          </button>
        )}
        <Link className="text-center underline" to="/login">
          Voltar para entrar
        </Link>
      </form>
    </AuthDialog>
  );
}
