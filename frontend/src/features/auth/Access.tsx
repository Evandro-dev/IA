import { useState, type SubmitEvent } from 'react';
import { useLocation, Link } from 'react-router';
import { z } from 'zod';
import { AuthDialog } from './AuthDialog';
import { useCooldown } from './useCooldown';
import { field, primary } from '@shared/Dialog';
import { change, explain, identity, type Session } from '@shared/api';
import { currentProof, clearProof } from './proof';
import { Password, NewPassword, validatePassword } from './Fields';
import { useAccessOptions } from './options';

import { proofResult as result } from './contracts';
import { Signup } from './Signup';
const titles = {
  signup: 'Ativar conta',
  recovery: 'Confirmar recuperação',
  verify: 'Confirmar solicitação',
  reset: 'Redefinir senha',
  forgot: 'Recuperar acesso',
  email: 'Confirmar novo e-mail',
  old: 'Alterar e-mail',
  done: 'Solicitação concluída',
  help: 'Criar conta',
};
type Step = keyof typeof titles;
export function Access({
  session,
  update,
  close,
}: {
  session: Session | null;
  update: (s: Session | null) => void;
  close: () => void;
}) {
  const { pathname, hash } = useLocation();
  const proof = currentProof();
  const [step, setStep] = useState<Step>(
    pathname === '/verify' ? 'verify' : pathname === '/register' ? 'help' : 'forgot',
  );
  const [csrf, setCsrf] = useState('');
  const [status, setStatus] = useState(''),
    [error, setError] = useState(''),
    [busy, setBusy] = useState(false);
  const [wait, setWait] = useCooldown();
  const [id] = useState(() => crypto.randomUUID());
  const { value: options, error: optionsError, reload } = useAccessOptions();
  async function submit(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy || wait || disabled) return;
    setBusy(true);
    setError('');
    setStatus('');
    const data = Object.fromEntries(new FormData(e.currentTarget));
    try {
      if (step === 'verify') {
        const r = await change('POST', '/auth/challenges/exchange', '', result, proof);
        if (proof === currentProof()) clearProof();
        setStep(r.next);
        setCsrf(r.csrf);
        return;
      }
      if (step === 'signup') {
        await change('POST', '/auth/registration/complete', csrf, z.unknown(), { request_id: id });
        setStatus('Conta criada. Entre com seu método de acesso.');
        setStep('done');
        return;
      }
      if (step === 'forgot') {
        const path = '/auth/password/forgot';
        const r = await change('POST', path, csrf, z.object({ message: z.string() }), {
          email: data.email,
          alternate: data.alternate === 'on',
        });
        setStatus(r.message);
        setWait(60);
        return;
      }
      if (step === 'email' || step === 'old' || step === 'recovery') {
        const s = await change('POST', '/auth/reauthenticate', session?.csrf ?? '', identity, {
          password: data.password,
          purpose: step === 'recovery' ? 'recovery' : 'email',
        });
        update(s);
        if (step === 'recovery') {
          await change('POST', '/me/recovery/complete', s.csrf, z.unknown(), { proof_csrf: csrf });
          setStatus('E-mail alternativo verificado. As outras sessões foram encerradas.');
        } else if (step === 'old') {
          await change('POST', '/me/email/start', s.csrf, z.unknown(), {
            email: data.email,
            proof_csrf: csrf,
          });
          setStatus(
            'Se o endereço estiver disponível, enviaremos um novo link. Abra-o nesta conta.',
          );
        } else {
          await change('POST', '/me/email/complete', s.csrf, z.unknown(), { proof_csrf: csrf });
          update(null);
          setStatus('Endereço confirmado. Entre novamente.');
        }
      } else {
        validatePassword(data.password, data.confirmation);
        await change('POST', '/auth/password/reset', csrf, z.unknown(), data);
        if (session) window.dispatchEvent(new Event('ia-session-check'));
        setStatus('Senha redefinida. Entre novamente.');
      }
      setStep('done');
    } catch (e) {
      setError(explain(e));
    } finally {
      setBusy(false);
    }
  }
  if (step === 'help' && options?.registration_mode === 'public' && options.documents)
    return (
      <Signup
        social={hash === '#provider-signup' || hash.startsWith('#provider-first-access:')}
        socialProof={
          hash.startsWith('#provider-first-access:')
            ? hash.slice('#provider-first-access:'.length)
            : ''
        }
        update={(s) => update(s)}
        providers={options.providers}
        setup={options.provider_setup}
        close={close}
        documents={options.documents}
        version={options.version}
      />
    );
  const disabled =
    (step === 'verify' && !proof?.token) ||
    step === 'help' ||
    step === 'done' ||
    ((step === 'email' || step === 'old' || step === 'recovery') && !session);
  return (
    <AuthDialog
      title={titles[step]}
      close={() => {
        if (!busy) close();
      }}
    >
      <form
        key={step}
        aria-busy={busy}
        aria-describedby={error ? 'access-error' : undefined}
        onSubmit={(e) => void submit(e)}
      >
        {step === 'verify' && (
          <p>
            {proof?.token
              ? 'Confirme a ação solicitada no e-mail. Se não fez o pedido, feche esta página.'
              : 'Link ausente ou inválido. Abra novamente a mensagem ou solicite um novo link.'}
          </p>
        )}
        {step === 'signup' && <p>Seu e-mail foi confirmado. Ative a conta para entrar.</p>}
        {optionsError && step === 'help' && (
          <p role="alert">
            Opções de cadastro indisponíveis.{' '}
            <button type="button" className="underline" onClick={reload}>
              Tentar novamente
            </button>
          </p>
        )}
        {step === 'help' && !optionsError && (
          <p>{options ? 'Cadastro fechado nesta instalação.' : 'Carregando acesso…'}</p>
        )}
        {(step === 'forgot' || step === 'old') && (
          <label>
            {step === 'old' ? 'Novo e-mail' : 'E-mail verificado'}
            <input
              data-initial-focus="true"
              maxLength={254}
              autoComplete="email"
              className={field}
              type="email"
              required
              name="email"
            />
          </label>
        )}
        {step === 'forgot' && (
          <>
            <p className="text-muted">
              Informe seu e-mail principal. Se você usa apenas um provedor de login, recupere o
              acesso com ele.
            </p>
            <label className="flex min-h-10 items-center gap-2">
              <input name="alternate" type="checkbox" />
              Usar o e-mail alternativo verificado
            </label>
          </>
        )}
        {step === 'reset' && <NewPassword />}
        {(step === 'email' || step === 'old' || step === 'recovery') &&
          (session ? (
            <Password label="Confirme sua senha" />
          ) : (
            <p>Entre com a conta original e solicite outra verificação.</p>
          ))}
        {error && (
          <p role="alert" id="access-error" className="text-danger">
            {error}
          </p>
        )}
        {status && <p role="status">{status}</p>}
        {!disabled && (
          <button className={primary} disabled={busy || !!wait}>
            {busy
              ? 'Processando…'
              : wait
                ? 'Reenviar em ' + wait + ' s'
                : step === 'forgot'
                  ? 'Enviar instruções'
                  : 'Confirmar'}
          </button>
        )}
        <Link
          className="text-center underline"
          replace
          to={session ? '/settings/account' : '/login'}
        >
          {session ? 'Voltar para a conta' : 'Voltar para entrar'}
        </Link>
      </form>
    </AuthDialog>
  );
}
