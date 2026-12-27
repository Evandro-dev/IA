import { useEffect, useState, type SubmitEvent } from 'react';
import { Link } from 'react-router';
import { change, explain } from '@shared/api';
import { Dialog, field, primary } from '@shared/Dialog';
import { Password, validatePassword } from './Fields';
import { notice } from './contracts';

type Props = { close: () => void; version: string; documents: { terms: string; privacy: string } };
export function Signup({ close, version, documents }: Props) {
  const [email, setEmail] = useState('');
  const [status, done] = useState('');
  const [error, fail] = useState('');
  const [busy, setBusy] = useState(false);
  const [wait, tick] = useState(0);
  useEffect(() => {
    if (!wait) return;
    const timer = setTimeout(() => tick(wait - 1), 1000);
    return () => clearTimeout(timer);
  }, [wait]);
  async function submit(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy || wait) return;
    const data = new FormData(e.currentTarget);
    setBusy(true);
    fail('');
    try {
      const password = data.get('password');
      if (!status) validatePassword(password ?? undefined, password ?? undefined);
      const result = await change(
        'POST',
        status ? '/auth/verification/resend' : '/auth/registration/start',
        '',
        notice,
        status
          ? { email }
          : {
              email,
              password,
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
    <Dialog title={status ? 'Verifique seu e-mail' : 'Criar conta'} close={close}>
      <form className="mx-auto grid max-w-sm gap-4 text-sm" onSubmit={(e) => void submit(e)}>
        {status ? (
          <p role="status">{status}</p>
        ) : (
          <>
            <label>
              Nome completo
              <input
                className={field}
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
            <Password fresh />
            <p className="text-xs text-muted">
              Use de 15 a 256 caracteres. Espaços fazem parte da senha.
            </p>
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
          <p role="alert" className="text-danger">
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
        {status && (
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
    </Dialog>
  );
}
