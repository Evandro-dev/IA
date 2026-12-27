import { useState } from 'react';
import { ChevronRight, ShieldCheck } from 'lucide-react';
import { Link } from 'react-router';
import { change, explain, identity } from '@shared/api';
import { Dialog, primary } from '@shared/Dialog';
import { Password, NewPassword, validatePassword } from '../auth/Fields';
import { Methods } from '../auth/Providers';
import { Group, Row, RowLink } from '../settings/Rows';
import { useDevices } from './Devices';
import type { AccountProps } from './Account';
export function Security({ session, update }: AccountProps) {
  const [editing, edit] = useState(false),
    [error, fail] = useState(''),
    [busy, wait] = useState(false),
    [status, done] = useState('');
  const devices = useDevices();
  async function save(form: HTMLFormElement) {
    if (busy) return;
    fail('');
    wait(true);
    try {
      const data = Object.fromEntries(new FormData(form));
      validatePassword(data.password, data.confirmation);
      update(await change('POST', '/me/password', session.csrf, identity, data));
      edit(false);
      done('Senha atualizada. As outras sessões foram encerradas.');
      devices.reload();
    } catch (e) {
      fail(explain(e));
    } finally {
      wait(false);
    }
  }
  return (
    <>
      {devices.value && devices.value.length > 1 && (
        <Link
          to="/settings/devices"
          className="mt-6 flex items-center gap-3 rounded-2xl bg-soft p-4"
        >
          <ShieldCheck size={20} />
          <div className="flex-1">
            <p className="font-medium">Revise seus acessos</p>
            <p className="text-xs text-muted">Encerre as sessões que você não reconhece.</p>
          </div>
          <ChevronRight size={16} />
        </Link>
      )}
      <Group title="Formas de entrar">
        {session.has_password === false ? (
          <Row
            label="Sem senha local"
            description="Recupere o acesso pelo provedor usado para entrar."
          />
        ) : (
          <button
            className="settings-action"
            onClick={() => {
              edit(true);
              fail('');
              done('');
            }}
          >
            <Row label="Senha" description="Gerencie a senha usada para entrar na conta.">
              Alterar <ChevronRight size={16} />
            </Row>
          </button>
        )}
        <Methods session={session} update={update} />
      </Group>
      {status && <p role="status">{status}</p>}
      <Group title="Sessões">
        <RowLink
          to="/settings/devices"
          label="Sessões ativas"
          description="Veja os dispositivos conectados e encerre acessos."
        >
          {devices.value?.length}
        </RowLink>
      </Group>
      {editing && (
        <Dialog title="Alterar senha" close={() => edit(false)}>
          <form
            className="grid gap-4 text-sm"
            onSubmit={(e) => {
              e.preventDefault();
              void save(e.currentTarget);
            }}
          >
            <Password name="current" label="Senha atual" />
            <NewPassword />
            <p className="text-muted">As outras sessões serão encerradas.</p>
            {error && (
              <p role="alert" className="text-danger">
                {error}
              </p>
            )}
            <button className={primary} disabled={busy}>
              Alterar senha
            </button>
          </form>
        </Dialog>
      )}
    </>
  );
}
