import { useState } from 'react';
import { z } from 'zod';
import { change, identity, explain } from '@shared/api';
import { Dialog, primary, field } from '@shared/Dialog';
import { Password } from '../auth/Fields';
import type { AccountProps } from './Account';

export function EmailChange({
  session,
  update,
  close,
  complete,
}: Omit<AccountProps, 'exit'> & { close: () => void; complete: (message: string) => void }) {
  const [busy, wait] = useState(false),
    [error, fail] = useState('');
  async function submit(form: HTMLFormElement) {
    if (busy) return;
    const data = new FormData(form);
    wait(true);
    fail('');
    try {
      const s = await change('POST', '/auth/reauthenticate', session.csrf, identity, {
        password: data.get('password'),
        purpose: 'email',
      });
      update(s);
      const result = await change(
        'POST',
        '/me/email/start',
        s.csrf,
        z.object({ next: z.enum(['old', 'email']) }),
        { email: data.get('email') },
      );
      complete(
        result.next === 'old'
          ? 'Confirme no e-mail anterior. Depois, informe o mesmo novo endereço novamente.'
          : 'Se o endereço estiver disponível, enviaremos o link. Abra-o nesta conta.',
      );
    } catch (e) {
      fail(explain(e));
    } finally {
      wait(false);
    }
  }
  return (
    <Dialog title="Verificar e-mail" close={close}>
      <form
        className="grid gap-4 text-sm"
        onSubmit={(e) => {
          e.preventDefault();
          void submit(e.currentTarget);
        }}
      >
        <p className="text-muted">
          A alteração requer confirmação por e-mail e encerra as sessões ao ser concluída.
        </p>
        <label>
          Novo e-mail
          <input
            className={field}
            name="email"
            type="email"
            autoComplete="email"
            required
            maxLength={254}
          />
        </label>
        <Password label="Senha atual" />
        {error && (
          <p role="alert" className="text-danger">
            {error}
          </p>
        )}
        <button className={primary} disabled={busy}>
          Verificar endereço
        </button>
      </form>
    </Dialog>
  );
}
