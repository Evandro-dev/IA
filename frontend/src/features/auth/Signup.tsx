import { useEffect, useState, type SubmitEvent } from 'react';
import { Link, useNavigate } from 'react-router';
import { change, explain, identity, type Session } from '@shared/api';
import { AuthDialog } from './AuthDialog';
import { useCooldown } from './useCooldown';
import { field, primary } from '@shared/Dialog';
import { Password, validateLength } from './Fields';
import { SocialLogin } from './Providers';
import { notice } from './contracts';
import { z } from 'zod';

type Props = {
  social: boolean;
  socialProof: string;
  update: (session: Session) => void;
  providers: string[];
  setup: boolean;
  close: () => void;
  version: string;
  documents: { terms: string; privacy: string };
};
const socialProfile = z.object({
  provider: z.string(),
  full_name: z.string(),
  email: z.string(),
  email_verified: z.boolean(),
});
const socialResult = z.union([notice, z.object({ session: identity })]);

export function Signup({
  social,
  socialProof,
  update,
  setup,
  providers,
  close,
  version,
  documents,
}: Props) {
  const go = useNavigate();
  const [email, setEmail] = useState('');
  const [fullName, setFullName] = useState('');
  const [emailVerified, setEmailVerified] = useState(false);
  const [profileReady, setProfileReady] = useState(!socialProof);
  const [profileError, setProfileError] = useState('');
  const [status, done] = useState('');
  const [error, fail] = useState('');
  const [busy, setBusy] = useState(false);
  const [wait, tick] = useCooldown();
  useEffect(() => {
    if (!socialProof) return;
    let active = true;
    void change('POST', '/auth/social/first-access', socialProof, socialProfile, {})
      .then((profile) => {
        if (!active) return;
        setFullName(profile.full_name);
        setEmail(profile.email);
        setEmailVerified(profile.email_verified);
        setProfileReady(true);
      })
      .catch((e: unknown) => {
        if (active) {
          setProfileError(explain(e));
          setProfileReady(false);
        }
      });
    return () => {
      active = false;
    };
  }, [socialProof]);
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
        social ? socialResult : notice,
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
      if ('session' in result) {
        update(result.session);
        void go('/', { replace: true });
        return;
      }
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
              <>
                <p>
                  Confira os dados recebidos do provedor. Após aceitar os documentos, sua conta será
                  criada sem senha local.
                </p>
                {profileError && (
                  <p role="alert" className="text-danger">
                    {profileError}
                  </p>
                )}
                {!profileReady && !profileError && (
                  <p role="status">Carregando dados do provedor…</p>
                )}
              </>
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
                value={social ? fullName : undefined}
                onChange={social ? (e) => setFullName(e.target.value) : undefined}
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
                readOnly={social && emailVerified}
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
        <button disabled={busy || !!wait || (social && !profileReady)} className={primary}>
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
