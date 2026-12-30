import { useState, type SubmitEvent } from 'react';
import { useLocation, useNavigate } from 'react-router';
import { z } from 'zod';
import { change, explain, identity } from '@shared/api';
import { Dialog, field, primary } from '@shared/Dialog';
import { Password } from '../auth/Fields';
import { start } from '../auth/providerFlow';
import { Row } from '../settings/Rows';
import { LoadState } from '@shared/LoadState';
import { useResource } from '@shared/hooks/useResource';
import type { AccountProps } from './Account';

const policy = z.object({ days: z.number().int().positive(), last_admin: z.boolean() });
const danger =
  'min-h-10 rounded-full bg-danger/10 px-4 font-medium text-danger hover:bg-danger/15 disabled:opacity-50';

export function Deletion(props: AccountProps) {
  const { hash } = useLocation();
  const go = useNavigate();
  const [open, show] = useState(false);
  const confirmed = hash === '#delete-confirmed';
  function close() {
    show(false);
    if (confirmed) void go('/settings/account', { replace: true });
  }
  return (
    <>
      <Row
        label="Excluir conta"
        description="Revise o prazo e o que será apagado antes de confirmar."
      >
        <button className={danger} onClick={() => show(true)}>
          Excluir conta
        </button>
      </Row>
      {(open || confirmed) && <Review {...props} confirmed={confirmed} close={close} />}
    </>
  );
}

function Review({
  session,
  update,
  exit,
  confirmed,
  close,
}: AccountProps & { confirmed: boolean; close: () => void }) {
  const data = useResource('/me/deletion', policy);
  const go = useNavigate();
  const [error, fail] = useState('');
  const [busy, wait] = useState(false);
  const [text, type] = useState('');
  const social = session.has_password === false;
  async function submit(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy || !data.value || data.value.last_admin) return;
    const form = new FormData(e.currentTarget);
    wait(true);
    fail('');
    try {
      if (social && !confirmed) {
        await start(session.method ?? '', session.csrf, 'verify_deletion');
        return;
      }
      if (text !== 'EXCLUIR') return;
      let csrf = session.csrf;
      if (!social) {
        const s = await change('POST', '/auth/reauthenticate', csrf, identity, {
          password: form.get('password'),
          purpose: 'deletion',
        });
        update(s);
        csrf = s.csrf;
      }
      const result = await change('POST', '/me/deletion', csrf, z.object({ due_at: z.string() }), {
        confirmation: text,
      });
      exit();
      void go('/login#deletion-pending', { replace: true, state: { due: result.due_at } });
    } catch (e) {
      fail(explain(e));
    } finally {
      wait(false);
    }
  }
  return (
    <Dialog
      title="Excluir conta"
      close={() => {
        if (!busy) close();
      }}
    >
      {!data.value ? (
        <LoadState {...data} />
      ) : data.value.last_admin ? (
        <p role="status">
          Esta é a última conta administradora ativa. É preciso ter outro administrador ativo para
          solicitar a exclusão.
        </p>
      ) : (
        <form className="grid gap-4 text-sm" aria-busy={busy} onSubmit={(e) => void submit(e)}>
          <p>
            O acesso será bloqueado agora. Todas as sessões serão encerradas e as tarefas em
            andamento serão interrompidas.
          </p>
          <p>
            Após <strong>{data.value.days} dias</strong>, a exclusão será irreversível. Seu perfil,
            conversas, projetos, memórias e arquivos exclusivos serão apagados. Arquivos ainda
            usados por outras contas serão preservados.
          </p>
          <p>
            Até o fim do prazo, use “Cancelar exclusão” na tela de entrada. As tarefas interrompidas
            não serão retomadas.
          </p>
          {social && !confirmed ? (
            <button disabled={busy} className={primary}>
              Confirmar com meu provedor
            </button>
          ) : (
            <>
              {!social && <Password label="Confirme sua senha" />}
              <label>
                Digite EXCLUIR para confirmar
                <input
                  name="confirmation"
                  autoComplete="off"
                  required
                  className={field}
                  value={text}
                  onChange={(e) => type(e.target.value)}
                />
              </label>
              <button className={danger} disabled={busy || text !== 'EXCLUIR'}>
                Agendar exclusão
              </button>
            </>
          )}
          {error && (
            <p role="alert" className="text-danger">
              {error}
            </p>
          )}
          <button type="button" disabled={busy} onClick={close}>
            Manter minha conta
          </button>
        </form>
      )}
    </Dialog>
  );
}
