import { useState } from 'react';
import { z } from 'zod';
import { Monitor, Globe } from 'lucide-react';
import { change, explain, identity } from '@shared/api';
import { Dialog, primary } from '@shared/Dialog';
import { Confirm } from '@shared/Confirm';
import { Password } from '../auth/Fields';
import { Group, Row } from '../settings/Rows';
import { LoadState } from '../settings/LoadState';
import { useResource } from '../settings/useResource';
import type { AccountProps } from './Account';

const devices = z.array(
  z.object({
    id: z.uuid(),
    current: z.boolean(),
    client: z.string(),
    method: z.string(),
    created_at: z.string(),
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
function Activity({ device: s, timeZone }: { device: Device; timeZone?: string }) {
  const format = new Intl.DateTimeFormat('pt-BR', {
    dateStyle: 'short',
    timeStyle: 'short',
    timeZone,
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
      {s.last_seen_at && <span className="block">Última atividade em {date(s.last_seen_at)}</span>}
      {idle && <span className="block">Sem nova atividade, expira em {date(idle)}</span>}
      <span className="block">Prazo máximo até {date(s.expires_at)}</span>
    </>
  );
}
function supportedZone(timeZone?: string | null) {
  if (!timeZone) return undefined;
  try {
    return new Intl.DateTimeFormat('pt-BR', { timeZone }).resolvedOptions().timeZone;
  } catch {
    return undefined;
  }
}
export function Devices({ session, update, exit }: AccountProps) {
  const data = useDevices();
  const profile = useResource('/me', zone);
  const [error, fail] = useState(''),
    [status, done] = useState(''),
    [busy, wait] = useState(false);
  const [pending, ask] = useState<Device | 'all'>();
  async function revoke(target: Device | 'all', password?: FormDataEntryValue | null) {
    if (busy) return;
    wait(true);
    fail('');
    done('');
    try {
      if (target === 'all') {
        const s = await change('POST', '/auth/reauthenticate', session.csrf, identity, {
          password,
          purpose: 'sessions',
        });
        update(s);
        await change('DELETE', '/me/sessions', s.csrf, z.unknown());
        exit();
      } else {
        await change('DELETE', '/me/sessions/' + target.id, session.csrf, z.unknown());
        done('Sessão encerrada.');
        data.reload();
      }
      ask(undefined);
    } catch (e) {
      fail(explain(e));
    } finally {
      wait(false);
    }
  }
  const timeZone = supportedZone(profile.value?.time_zone);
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
                    description={<Activity device={s} timeZone={timeZone} />}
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
            Navegadores aproximados · Horários em {timeZone ?? 'seu fuso local'}.
          </p>
          {session.has_password !== false && (
            <Group title="Gerenciar acesso">
              <Row
                label="Encerrar todas as sessões"
                description="Inclui a sessão atual. Você precisará entrar novamente."
              >
                <button
                  disabled={busy}
                  className="settings-select text-danger"
                  onClick={() => {
                    fail('');
                    ask('all');
                  }}
                >
                  Sair de todos
                </button>
              </Row>
            </Group>
          )}
        </>
      )}
      {status && <p role="status">{status}</p>}
      {error && pending !== 'all' && (
        <p role="alert" className="text-danger">
          {error}
        </p>
      )}
      {pending === 'all' ? (
        <Dialog title="Encerrar todas as sessões" close={() => ask(undefined)}>
          <form
            className="grid gap-4"
            onSubmit={(e) => {
              e.preventDefault();
              void revoke('all', new FormData(e.currentTarget).get('password'));
            }}
          >
            <Password label="Confirme a senha para sair de todos os dispositivos" />
            {error && (
              <p role="alert" className="text-danger">
                {error}
              </p>
            )}
            <button disabled={busy} className={primary}>
              Confirmar e sair
            </button>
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
const zone = z.object({ time_zone: z.string().nullable() });
