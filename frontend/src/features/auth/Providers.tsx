import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router';
import { z } from 'zod';
import { change, get, explain, identity, type Session } from '@shared/api';
import { primary } from '@shared/Dialog';
import { AuthDialog } from './AuthDialog';
import { Password } from './Fields';
import { useOptions } from './options';

const labels: Record<string, string> = {
  github: 'GitHub',
  google: 'Google',
  microsoft: 'Microsoft',
};
const methods = z.array(z.object({ provider: z.string(), id: z.uuid() }));
export async function start(name: string, csrf = '') {
  if (name !== 'google' && name !== 'microsoft') throw new Error('Provedor indisponível.');
  const result = await change(
    'POST',
    '/auth/oidc/' + name + '/start',
    csrf,
    z.object({ url: z.url() }),
    { action: csrf ? 'link' : 'login' },
  );
  const url = new URL(result.url);
  if (
    url.protocol !== 'https:' ||
    url.username ||
    url.password ||
    url.host !== (name === 'google' ? 'accounts.google.com' : 'login.microsoftonline.com')
  )
    throw new Error('Provedor não autorizado.');
  location.assign(url);
}
export function SocialLogin({
  providers,
  fail,
}: {
  providers: string[];
  fail: (s: string) => void;
}) {
  const names = providers.filter((name) => name === 'google' || name === 'microsoft');
  const [busy, wait] = useState(false);
  if (!names.length) return null;
  return (
    <>
      {names.map((name) => (
        <button
          className="rounded-full border border-control px-4 py-2 text-sm"
          type="button"
          key={name}
          disabled={busy}
          onClick={() => {
            wait(true);
            void start(name).catch((e: unknown) => {
              fail(explain(e));
              wait(false);
            });
          }}
        >
          Entrar com {labels[name]}
        </button>
      ))}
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
}: {
  session: Session | null;
  update: Props['update'];
  failed: boolean;
}) {
  const go = useNavigate();
  const [error, fail] = useState(failed ? 'O provedor não confirmou a operação.' : '');
  function close() {
    void go(session ? '/settings/security' : '/login', { replace: true });
  }
  return (
    <AuthDialog title="Confirmar acesso" close={close}>
      {error ? (
        <p role="alert">{error}</p>
      ) : (
        <button
          className={primary}
          onClick={() =>
            void change('POST', '/auth/oidc/complete', session?.csrf ?? '', identity, {})
              .then((s) => {
                update(s);
                void go(session ? '/settings/security' : '/', { replace: true });
              })
              .catch((e: unknown) => fail(explain(e)))
          }
        >
          {session ? 'Confirmar vínculo' : 'Concluir login'}
        </button>
      )}
    </AuthDialog>
  );
}
