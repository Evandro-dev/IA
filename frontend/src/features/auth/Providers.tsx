import { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router';
import { z } from 'zod';
import { change, get, explain, identity, type Session } from '@shared/api';
import { primary } from '@shared/Dialog';
import { AuthDialog } from './AuthDialog';
import { Password } from './Fields';
import { ProviderMark } from './ProviderMark';
import { ProviderSetup, order, type ProviderName } from './ProviderSetup';
import { useOptions } from './options';

const labels: Record<string, string> = {
  github: 'GitHub',
  google: 'Google',
  microsoft: 'Microsoft',
};
const methods = z.array(z.object({ provider: z.string(), id: z.uuid() }));
const firstAccess = z.object({
  next: z.literal('first_access'),
  provider: z.string(),
  csrf: z.string(),
});
const providerCompletion = z.union([identity, firstAccess]);
type Action = 'login' | 'register' | 'link' | 'cancel_deletion' | 'verify_deletion';
const hosts: Record<string, string> = {
  github: 'github.com',
  google: 'accounts.google.com',
  microsoft: 'login.microsoftonline.com',
};
export async function start(name: string, csrf = '', action: Action = csrf ? 'link' : 'login') {
  if (!Object.hasOwn(hosts, name)) throw new Error('Provedor indisponível.');
  const result = await change(
    'POST',
    (name === 'github' ? '/auth/oauth/' : '/auth/oidc/') + name + '/start',
    csrf,
    z.object({ url: z.url() }),
    { action },
  );
  const url = new URL(result.url);
  if (url.protocol !== 'https:' || url.username || url.password || url.host !== hosts[name])
    throw new Error('Provedor não autorizado.');
  location.assign(url);
}
export function SocialLogin({
  providers,
  setup = false,
  action = 'login',
  fail,
}: {
  providers: string[];
  setup?: boolean;
  action?: 'login' | 'register' | 'cancel_deletion';
  fail: (message: string) => void;
}) {
  const [busy, wait] = useState<ProviderName>();
  const [config, configure] = useState<ProviderName>();
  const names = order.filter((name) => providers.includes(name) || setup);
  if (!names.length) return null;
  const compact = action === 'register';
  const label =
    action === 'register' ? 'Criar conta' : action === 'cancel_deletion' ? 'Reativar' : 'Entrar';
  function connect(name: ProviderName) {
    if (!providers.includes(name)) {
      configure(config === name ? undefined : name);
      return;
    }
    wait(name);
    fail('');
    void start(name, '', action).catch((e: unknown) => {
      fail(explain(e));
      wait(undefined);
    });
  }
  return (
    <>
      <div className="grid gap-2" data-providers>
        <div className={compact ? 'grid grid-cols-3 gap-1.5' : 'grid gap-2'}>
          {names.map((name) => {
            const active = providers.includes(name);
            return (
              <button
                key={name}
                type="button"
                aria-label={active ? label + ' com ' + labels[name] : 'Configurar ' + labels[name]}
                className={
                  'relative flex min-h-11 items-center justify-center rounded-xl border border-line bg-canvas font-medium shadow-xs hover:bg-soft disabled:opacity-60 ' +
                  (compact ? 'flex-col gap-0.5 py-2 text-xs' : 'gap-2 px-3 text-sm')
                }
                aria-expanded={active ? undefined : config === name}
                aria-controls={!active && config === name ? 'provider-setup' : undefined}
                disabled={!!busy}
                onClick={() => connect(name)}
              >
                <span className={compact ? '' : 'absolute left-3'}>
                  <ProviderMark name={name} />
                </span>
                {busy === name
                  ? 'Conectando…'
                  : active && !compact
                    ? label + ' com ' + labels[name]
                    : labels[name]}
                {!active && (
                  <span
                    className={
                      compact ? 'text-[11px] text-muted' : 'absolute right-3 text-xs text-muted'
                    }
                  >
                    {config === name ? 'Fechar' : 'Configurar'}
                  </span>
                )}
              </button>
            );
          })}
        </div>
        {config && !providers.includes(config) && <ProviderSetup key={config} name={config} />}
      </div>
      <div className="flex items-center gap-3 text-xs text-muted">
        <span className="h-px flex-1 bg-line" />
        ou
        <span className="h-px flex-1 bg-line" />
      </div>
    </>
  );
}
type Props = { session: Session; update: (s: Session) => void };
export function Methods({ session, update }: Props) {
  const options = useOptions();
  const [links, set] = useState<z.infer<typeof methods>>([]);
  const [error, fail] = useState(''),
    [tick, refresh] = useState(0);
  useEffect(() => {
    const c = new AbortController();
    void get('/me/identities', methods, c.signal)
      .then(set)
      .catch((e: unknown) => {
        if (!c.signal.aborted) fail(explain(e));
      });
    return () => c.abort();
  }, [tick]);
  async function action(password: string, name: string, id?: string) {
    try {
      const s = await change('POST', '/auth/reauthenticate', session.csrf, identity, {
        purpose: 'identity',
        password,
      });
      update(s);
      if (id) {
        await change('DELETE', '/me/identities/' + id, s.csrf, z.unknown());
        refresh(tick + 1);
      } else await start(name, s.csrf);
    } catch (e) {
      fail(explain(e));
    }
  }
  const names = new Set([...(options?.providers ?? []), ...links.map((m) => m.provider)]);
  if (!names.size && !error) return null;
  return (
    <div className="grid divide-y divide-line text-sm">
      {error && <p role="alert">{error}</p>}
      {[...names].map((name) => {
        const id = links.find((l) => l.provider === name)?.id;
        return (
          <details key={name} className="py-4">
            <summary>
              {id ? 'Desvincular' : 'Vincular'} {labels[name]}
            </summary>
            {session.has_password === false ? (
              <p>
                O vínculo é gerenciado pela identidade de acesso. Alterações exigem nova confirmação
                pelo provedor.
              </p>
            ) : session.method === name ? (
              <p>Entre com senha local antes de remover este método.</p>
            ) : (
              <form
                className="grid gap-3 py-3"
                onSubmit={(e) => {
                  e.preventDefault();
                  void action(new FormData(e.currentTarget).get('password') as string, name, id);
                  e.currentTarget.reset();
                }}
              >
                {!id && (
                  <p>
                    Você será redirecionado ao provedor. Conclua seus envios e salve o rascunho
                    antes de sair.
                  </p>
                )}
                <Password label="Confirme sua senha" />
                <button className={primary}>{id ? 'Confirmar remoção' : 'Continuar'}</button>
              </form>
            )}
          </details>
        );
      })}
    </div>
  );
}
export function ProviderReturn({
  session,
  update,
  failed,
  hash,
}: {
  session: Session | null;
  update: Props['update'];
  failed: boolean;
  hash: string;
}) {
  const go = useNavigate();
  const cancel = hash === '#cancel-confirm';
  const verify = hash === '#deletion-confirm';
  const [busy, wait] = useState(false);
  const autoStarted = useRef(false);
  const automaticLogin = hash === '#provider-login' && !session;
  const [error, fail] = useState(
    failed || (verify && !session) || (cancel && session)
      ? 'O provedor não confirmou a operação.'
      : '',
  );
  function close() {
    if (!busy) void go(session ? '/settings/security' : '/login', { replace: true });
  }
  const complete = useCallback(async () => {
    if (busy) return;
    wait(true);
    try {
      if (cancel) {
        await change('POST', '/auth/social/cancel-deletion', '', z.unknown(), {});
        void go('/login#reactivated', { replace: true });
        return;
      }
      const result = await change(
        'POST',
        '/auth/oidc/complete',
        session?.csrf ?? '',
        providerCompletion,
        {},
      );
      if ('next' in result) {
        void go('/register#provider-first-access:' + result.csrf, { replace: true });
        return;
      }
      update(result);
      void go(
        verify ? '/settings/account#delete-confirmed' : session ? '/settings/security' : '/',
        { replace: true },
      );
    } catch (e) {
      fail(explain(e));
    } finally {
      wait(false);
    }
  }, [busy, cancel, go, session, update, verify]);
  useEffect(() => {
    if (automaticLogin && !autoStarted.current && !failed) {
      autoStarted.current = true;
      void complete();
    }
  }, [automaticLogin, failed, complete]);

  return (
    <AuthDialog
      title={automaticLogin ? 'Entrando com o provedor' : 'Confirmar acesso'}
      close={close}
    >
      {error ? (
        <p role="alert">{error}</p>
      ) : automaticLogin ? (
        <p role="status">Validando sua sessão com o provedor…</p>
      ) : (
        <button className={primary} disabled={busy} onClick={() => void complete()}>
          {cancel
            ? 'Cancelar exclusão'
            : verify
              ? 'Voltar à confirmação'
              : session
                ? 'Confirmar vínculo'
                : 'Concluir login'}
        </button>
      )}
    </AuthDialog>
  );
}
