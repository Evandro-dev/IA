import { useState, type SubmitEvent } from 'react';
import { Pencil } from 'lucide-react';
import { change, explain, identity } from '@shared/api';
import { Dialog, field, icon, primary } from '@shared/Dialog';
import { Password } from '../auth/Fields';
import { Row } from '../settings/Rows';
import type { AccountProps } from './Account';

export function Username({ session, update }: Pick<AccountProps, 'session' | 'update'>) {
  const [open, edit] = useState(false);
  const [busy, wait] = useState(false);
  const [error, fail] = useState('');
  const [saved, done] = useState(false);
  function close() {
    if (!busy) edit(false);
  }
  async function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = event.currentTarget;
    const data = new FormData(form);
    if (!data.has('confirm')) return;
    wait(true);
    fail('');
    try {
      const current = await change('POST', '/auth/reauthenticate', session.csrf, identity, {
        purpose: 'username',
        password: data.get('password'),
      });
      update(current);
      const next = await change('PATCH', '/me/username', current.csrf, identity, {
        username: data.get('username'),
        confirm: true,
      });
      update(next);
      edit(false);
      done(true);
    } catch (e) {
      fail(explain(e));
      const input = form.querySelector('input[type=password], input[name=password]');
      if (input instanceof HTMLInputElement) input.value = '';
    } finally {
      wait(false);
    }
  }
  return (
    <>
      <Row
        label="Nome de usuário"
        description={
          saved ? (
            <span role="status">Nome de usuário atualizado.</span>
          ) : (
            'Identificador privado para entrar na sua conta.'
          )
        }
      >
        <span>{/^u_[0-9a-f]{32}$/.test(session.username) ? 'Login legado' : session.username}</span>
        {session.has_password !== false && (
          <button
            type="button"
            aria-label="Editar nome de usuário"
            title="Editar nome de usuário"
            className={icon}
            onClick={() => {
              fail('');
              done(false);
              edit(true);
            }}
          >
            <Pencil size={15} />
          </button>
        )}
      </Row>
      {open && (
        <Dialog title="Editar nome de usuário" close={close}>
          <form className="grid gap-4 text-sm" onSubmit={(e) => void submit(e)}>
            <label>
              Novo nome de usuário
              <input
                name="username"
                data-initial-focus="true"
                aria-describedby="username-help"
                required
                minLength={3}
                maxLength={30}
                className={field}
                autoComplete="off"
                autoCapitalize="none"
                spellCheck={false}
                pattern="[A-Za-z0-9][A-Za-z0-9_.\-]{1,28}[A-Za-z0-9]"
              />
            </label>
            <p className="text-muted" id="username-help">
              Use de 3 a 30 letras sem acento, números, pontos, hífens ou sublinhados. Comece e
              termine com letra ou número. O nome será salvo em minúsculas.
            </p>
            <Password label="Confirme sua senha" />
            <label className="flex min-h-11 items-start gap-3">
              <input className="mt-1 size-4 shrink-0" required type="checkbox" name="confirm" />
              Entendo que meu login anterior deixará de funcionar e só poderei alterar o nome de
              usuário novamente em 30 dias.
            </label>
            {error && (
              <p role="alert" className="text-danger">
                {error}
              </p>
            )}
            <div className="flex flex-wrap justify-end gap-4">
              <button type="button" disabled={busy} onClick={close}>
                Cancelar
              </button>
              <button className={primary} disabled={busy}>
                {busy ? 'Salvando…' : 'Salvar nome de usuário'}
              </button>
            </div>
          </form>
        </Dialog>
      )}
    </>
  );
}
