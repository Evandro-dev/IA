import { useState } from 'react';
import { SecurityHistory } from './SecurityHistory';
import { useLocation, useNavigate } from 'react-router';
import { start } from '../auth/providerFlow';
import { z } from 'zod';
import { Monitor, Globe } from 'lucide-react';
import { change, explain, identity } from '@shared/api';
import { Dialog, primary } from '@shared/Dialog';
import { Confirm } from '@shared/Confirm';
import { Password } from '../auth/Fields';
import { Group, Row } from '../settings/Rows';
import { LoadState } from '@shared/LoadState';
import { useResource } from '@shared/hooks/useResource';
import type { AccountProps } from './Account';

const devices = z.array(
  z.object({
    id: z.uuid(),
    current: z.boolean(),
    client: z.string(),
    method: z.string(),
    created_at: z.string(),
    authenticated_at: z.string().nullish(),
    last_seen_at: z.string().nullable(),
    expires_at: z.string(),
    idle_expires_at: z.string().nullable(),
  }),
);
type Device = z.infer<typeof devices>[number];
const methods: Record<string, string> = {
  password: 'Senha',
  google: 'Google',
  github: 'GitHub',
  microsoft: 'Microsoft',
};
export function useDevices() {
  return useResource('/me/sessions', devices);
}
function Activity({ device: s }: { device: Device }) {
  const format = new Intl.DateTimeFormat('pt-BR', {
    dateStyle: 'short',
    timeStyle: 'short',
  });
  const date = (value: string) => format.format(new Date(value));
  const idle =
    s.idle_expires_at && Date.parse(s.idle_expires_at) < Date.parse(s.expires_at)
      ? s.idle_expires_at
      : null;
  return (
    <>
      <span className="block">
        {methods[s.method] ?? 'Outro método'} · Início em {date(s.created_at)}
      </span>
      {s.authenticated_at &&
        Math.abs(Date.parse(s.authenticated_at) - Date.parse(s.created_at)) > 60000 && (
          <span className="block">Identidade reconfirmada em {date(s.authenticated_at)}</span>
        )}
      {s.last_seen_at && <span className="block">Última atividade em {date(s.last_seen_at)}</span>}
      {idle && <span className="block">Sem nova atividade, expira em {date(idle)}</span>}
      <span className="block">Prazo máximo até {date(s.expires_at)}</span>
    </>
  );
}
type Scope = 'all' | 'others';
export function Devices({ session, update, exit }: AccountProps) {
  const data = useDevices();
  const { hash } = useLocation();
  const go = useNavigate();
  const verified = hash === '#sessions-verified';
  const social = session.has_password === false;
  function close() {
    ask(undefined);
    if (verified) void go('/settings/devices', { replace: true });
  }
  const [error, fail] = useState(''),
    [status, done] = useState(''),
    [busy, wait] = useState(false);
  const [pending, ask] = useState<Device | Scope>();
  async function revoke(target: Device | Scope, password?: FormDataEntryValue | null) {
    if (busy) return;
    wait(true);
    fail('');
    done('');
    try {
      if (typeof target === 'string') {
        let csrf = session.csrf;
        if (social && !verified) {
          await start(session.method ?? '', csrf, 'verify_sessions');
          return;
        }
        if (!social) {
          const s = await change('POST', '/auth/reauthenticate', csrf, identity, {
            password,
            purpose: 'sessions',
          });
          update(s);
          csrf = s.csrf;
        }
        await change(
          'DELETE',
          target === 'all' ? '/me/sessions' : '/me/sessions?keep_current=true',
          csrf,
          z.unknown(),
        );
        if (target === 'all') {
          close();
          exit();
          return;
        }
        data.reload();
        done('Outras sessões encerradas. Você continua conectado aqui.');
      } else {
        await change('DELETE', '/me/sessions/' + target.id, session.csrf, z.unknown());
        done('Sessão encerrada.');
        data.reload();
      }
      close();
    } catch (e) {
      fail(explain(e));
    } finally {
      wait(false);
    }
  }
  const bulk = typeof pending === 'string';
  const verify = social && !verified;
  function choose(target: Scope) {
    fail('');
    ask(target);
  }
  return (
    <>
      <LoadState {...data} />
      {data.value && (
        <>
          <Group title={'Sessões ativas · ' + data.value.length}>
            {data.value.map((s) => (
              <div className="flex items-start gap-3" key={s.id}>
                {s.current ? (
                  <Monitor size={19} className="mt-4 shrink-0" />
                ) : (
                  <Globe size={19} className="mt-4 shrink-0" />
                )}
                <div className="min-w-0 flex-1">
                  <Row
                    label={s.client + (s.current ? ' · Este dispositivo' : '')}
                    description={<Activity device={s} />}
                  >
                    {!s.current && (
                      <button
                        className="settings-select"
                        disabled={busy}
                        onClick={() => {
                          fail('');
                          ask(s);
                        }}
                      >
                        Encerrar
                      </button>
                    )}
                  </Row>
                </div>
              </div>
            ))}
          </Group>
          <p className="text-xs text-muted">
            Navegador e sistema são estimativas. Cada sessão representa um acesso, inclusive em
            outro perfil do mesmo dispositivo. Horários locais.
          </p>
          <button
            type="button"
            className="mt-3 text-sm underline"
            disabled={busy || data.loading}
            onClick={data.reload}
          >
            Atualizar lista
          </button>
          {verified && (
            <p role="status" className="mt-3 text-sm">
              Identidade confirmada. Escolha os acessos que deseja encerrar.
            </p>
          )}
          <Group title="Gerenciar acesso">
            {data.value.length > 1 && (
              <Row label="Encerrar as outras sessões" description="Mantenha apenas este acesso.">
                <button
                  disabled={busy}
                  className="settings-select"
                  onClick={() => choose('others')}
                >
                  Sair dos outros
                </button>
              </Row>
            )}
            <Row
              label="Encerrar todas as sessões"
              description="Inclui a sessão atual. Você precisará entrar novamente."
            >
              <button
                disabled={busy}
                className="settings-select text-danger"
                onClick={() => choose('all')}
              >
                Sair de todos
              </button>
            </Row>
          </Group>
          <SecurityHistory key={status + data.value.length} />
        </>
      )}
      {status && <p role="status">{status}</p>}
      {error && !bulk && (
        <p role="alert" className="text-danger">
          {error}
        </p>
      )}
      {bulk ? (
        <Dialog
          title={pending === 'all' ? 'Encerrar todas as sessões' : 'Encerrar as outras sessões'}
          close={close}
        >
          <form
            className="grid gap-4"
            onSubmit={(e) => {
              e.preventDefault();
              void revoke(pending, new FormData(e.currentTarget).get('password'));
            }}
          >
            <p>
              {pending === 'all'
                ? 'Você também sairá deste dispositivo.'
                : 'Somente esta sessão permanecerá ativa.'}
            </p>
            {!social && <Password label="Confirme sua senha" />}
            {error && (
              <p role="alert" className="text-danger">
                {error}
              </p>
            )}
            <div className="flex flex-wrap justify-end gap-3">
              <button type="button" disabled={busy} onClick={close}>
                Cancelar
              </button>
              <button disabled={busy} className={primary}>
                {verify
                  ? 'Confirmar com ' + (methods[session.method ?? ''] ?? 'o provedor')
                  : pending === 'all'
                    ? 'Confirmar e sair'
                    : 'Encerrar outras sessões'}
              </button>
            </div>
          </form>
        </Dialog>
      ) : (
        pending && (
          <Confirm
            title="Encerrar sessão?"
            detail={
              'O acesso de ' +
              pending.client +
              ' será encerrado. Sua sessão atual continuará ativa.'
            }
            action="Encerrar sessão"
            close={() => ask(undefined)}
            accept={() => {
              ask(undefined);
              void revoke(pending);
            }}
          />
        )
      )}
    </>
  );
}
