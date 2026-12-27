import { useState } from 'react';
import { z } from 'zod';
import { change, identity, explain } from '@shared/api';
import { Dialog, field, primary } from '@shared/Dialog';
import { recoveryAddress, notice } from '../auth/contracts';
import { Password } from '../auth/Fields';
import { useResource } from '../settings/useResource';
import { LoadState } from '../settings/LoadState';
import { Group, Row } from '../settings/Rows';
import type { AccountProps } from './Account';

export function Recovery({ session, update }: Pick<AccountProps, 'session' | 'update'>) {
  const address = useResource('/me/recovery', recoveryAddress);
  const [editing, open] = useState<'add' | 'remove'>();
  const [status, done] = useState('');
  const [error, fail] = useState('');
  const [busy, wait] = useState(false);
  async function submit(form: HTMLFormElement) {
    if (busy) return;
    wait(true);
    fail('');
    const data = new FormData(form);
    try {
      const s = await change('POST', '/auth/reauthenticate', session.csrf, identity, {
        purpose: 'recovery',
        password: data.get('password'),
      });
      update(s);
      if (editing === 'remove') {
        await change('DELETE', '/me/recovery', s.csrf, z.unknown());
        address.reload();
        done('E-mail alternativo removido.');
      } else {
        const r = await change('POST', '/me/recovery/start', s.csrf, notice, {
          email: data.get('email'),
        });
        done(r.message);
      }
      open(undefined);
    } catch (e) {
      fail(explain(e));
    } finally {
      wait(false);
    }
  }
  const email = address.value?.email;
  return (
    <Group title="Recuperação">
      {address.value ? (
        <Row
          label="E-mail alternativo"
          description={email ?? 'Use outro endereço para recuperar a senha. Ele não permite login.'}
        >
          <button
            className="min-h-10 underline"
            onClick={() => {
              fail('');
              open('add');
            }}
          >
            {email ? 'Substituir' : 'Adicionar'}
          </button>
          {email && (
            <button
              className="min-h-10 text-danger"
              onClick={() => {
                fail('');
                open('remove');
              }}
            >
              Remover
            </button>
          )}
        </Row>
      ) : (
        <LoadState {...address} />
      )}
      {status && (
        <p role="status" className="text-sm">
          {status}
        </p>
      )}
      {editing && (
        <Dialog
          title={
            editing === 'remove' ? 'Remover e-mail alternativo' : 'Adicionar e-mail alternativo'
          }
          close={() => {
            if (!busy) open(undefined);
          }}
        >
          <form
            className="grid gap-4 text-sm"
            onSubmit={(e) => {
              e.preventDefault();
              void submit(e.currentTarget);
            }}
          >
            {editing === 'remove' ? (
              <p>
                A recuperação permanecerá disponível no endereço principal. As outras sessões serão
                encerradas.
              </p>
            ) : (
              <>
                <label>
                  Endereço alternativo
                  <input
                    required
                    type="email"
                    name="email"
                    autoComplete="email"
                    maxLength={254}
                    className={field}
                  />
                </label>
                <p>
                  Confirme o link nesta conta. As outras sessões serão encerradas após a
                  verificação.
                </p>
              </>
            )}
            <Password label="Confirme sua senha" />
            {error && (
              <p role="alert" className="text-danger">
                {error}
              </p>
            )}
            <div className="flex flex-wrap justify-end gap-3">
              <button
                data-initial-focus={editing === 'remove'}
                disabled={busy}
                type="button"
                onClick={() => open(undefined)}
              >
                Cancelar
              </button>
              <button disabled={busy} className={primary}>
                {editing === 'remove' ? 'Confirmar remoção' : 'Enviar verificação'}
              </button>
            </div>
          </form>
        </Dialog>
      )}
    </Group>
  );
}
