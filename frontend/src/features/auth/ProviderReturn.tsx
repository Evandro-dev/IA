import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router';
import { z } from 'zod';
import { change, explain, identity, type Session } from '@shared/api';
import { primary } from '@shared/Dialog';
import { AuthDialog } from './AuthDialog';

const automatic = new Map([
  ['#provider-login', { mode: 'access', path: '/' }],
  ['#provider-username', { mode: 'verify_username', path: '/settings/account#username-verified' }],
  ['#provider-sessions', { mode: 'verify_sessions', path: '/settings/devices#sessions-verified' }],
]);

type Props = {
  session: Session | null;
  update: (s: Session) => void;
  failed: boolean;
  hash: string;
};

export function ProviderReturn({ session, update, failed, hash }: Props) {
  const go = useNavigate();
  const cancel = hash === '#cancel-confirm';
  const verify = hash === '#deletion-confirm';
  const flow = automatic.get(hash);
  const [busy, wait] = useState(false);
  const [error, fail] = useState('');
  const csrf = session?.csrf ?? '';
  const invalid = failed || (cancel || flow?.mode === 'access' ? !!session : !session);
  const attempt = useRef<Promise<Session> | null>(null);
  useEffect(() => {
    if (!flow || invalid) return;
    let active = true;
    // StrictMode may run effects twice. The server consumes this grant exactly once.
    attempt.current ??= change('POST', '/auth/oidc/complete', csrf, identity, { mode: flow.mode });
    void attempt.current
      .then((s) => {
        if (!active) return;
        update(s);
        void go(flow.path, { replace: true });
      })
      .catch((e: unknown) => {
        if (active) fail(explain(e));
      });
    return () => {
      active = false;
    };
  }, [flow, invalid, csrf, go, update]);

  function close() {
    if (!busy) void go(session ? '/settings/security' : '/login', { replace: true });
  }
  async function confirm() {
    if (busy || invalid || flow) return;
    wait(true);
    try {
      if (cancel) {
        await change('POST', '/auth/social/cancel-deletion', '', z.unknown(), {});
        void go('/login#reactivated', { replace: true });
        return;
      }
      const s = await change('POST', '/auth/oidc/complete', csrf, identity, { mode: 'confirm' });
      update(s);
      void go(verify ? '/settings/account#delete-confirmed' : '/settings/security', {
        replace: true,
      });
    } catch (e) {
      fail(explain(e));
    } finally {
      wait(false);
    }
  }
  if (error || invalid)
    return (
      <AuthDialog title="Não foi possível continuar" close={close}>
        <p role="alert">
          {error ||
            (failed
              ? 'O Orion não conseguiu validar o retorno do provedor. Inicie uma nova tentativa nesta aba.'
              : 'Sua sessão mudou durante o acesso. Reinicie a operação nesta aba.')}
        </p>
        <button className={primary} onClick={close}>
          {session ? 'Voltar à segurança' : 'Voltar para entrar'}
        </button>
      </AuthDialog>
    );
  if (flow)
    return (
      <p role="status" className="sr-only">
        Validando o acesso…
      </p>
    );
  return (
    <AuthDialog
      title={cancel ? 'Recuperar conta' : verify ? 'Revisar exclusão' : 'Vincular provedor'}
      close={close}
    >
      <button className={primary} disabled={busy} onClick={() => void confirm()}>
        {cancel ? 'Cancelar exclusão' : verify ? 'Voltar à confirmação' : 'Confirmar vínculo'}
      </button>
    </AuthDialog>
  );
}
