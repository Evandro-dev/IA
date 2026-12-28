import { useState, type SubmitEvent } from 'react';
import { Link, useLocation, useNavigate } from 'react-router';
import { z } from 'zod';
import { change, explain } from '@shared/api';
import { field, primary } from '@shared/Dialog';
import { AuthDialog } from './AuthDialog';
import { SocialLogin } from './Providers';
import { Password } from './Fields';

export function CancelDeletion({ providers, close }: { providers: string[]; close: () => void }) {
  const location = useLocation();
  const hash = location.hash;
  const due = z
    .object({ due: z.iso.datetime({ offset: true }) })
    .safeParse(location.state as unknown);
  const [busy, wait] = useState(false);
  const [error, fail] = useState('');
  const go = useNavigate();
  async function submit(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy) return;
    wait(true);
    fail('');
    try {
      await change(
        'POST',
        '/auth/deletion/cancel',
        '',
        z.unknown(),
        Object.fromEntries(new FormData(e.currentTarget)),
      );
      void go('/login#reactivated', { replace: true });
    } catch (e) {
      fail(explain(e));
    } finally {
      wait(false);
    }
  }
  const pending = hash === '#deletion-pending' && due.success;
  return (
    <AuthDialog
      title={pending ? 'Exclusão agendada' : 'Cancelar exclusão'}
      close={() => {
        if (!busy) close();
      }}
    >
      <form onSubmit={(e) => void submit(e)} aria-busy={busy}>
        <p>
          {pending
            ? 'As sessões foram encerradas. Você pode cancelar até ' +
              new Date(due.data.due).toLocaleString('pt-BR') +
              '.'
            : 'Durante o prazo de cancelamento, confirme sua identidade para reativar a conta.'}
        </p>
        <SocialLogin providers={providers} fail={fail} action="cancel_deletion" />
        <label>
          E-mail ou usuário
          <input
            name="identifier"
            required
            maxLength={254}
            autoComplete="username"
            autoCapitalize="none"
            className={field}
          />
        </label>
        <Password />
        {error && (
          <p role="alert" className="text-danger">
            {error}
          </p>
        )}
        <button className={primary} disabled={busy}>
          Cancelar exclusão
        </button>
        <Link to="/login" replace className="text-center underline">
          Voltar para entrar
        </Link>
      </form>
    </AuthDialog>
  );
}
