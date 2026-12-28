import { useState } from 'react';
import axios from 'axios';
import { Pencil, ChevronDown } from 'lucide-react';
import { z } from 'zod';
import { change, explain, get, type Session } from '@shared/api';
import { Dialog, icon, primary } from '@shared/Dialog';
import { Names } from '../auth/Fields';
import { useOptions } from '../auth/options';
import { Row, Group } from '../settings/Rows';
import { LoadState } from '../settings/LoadState';
import { useResource } from '../settings/useResource';
import { Deletion } from './Deletion';
import { Username } from './Username';
import { Recovery } from './Recovery';
import { EmailChange } from './EmailChange';

const profile = z.object({
  full_name: z.string(),
  display_name: z.string().nullable(),
  time_zone: z.string().nullable(),
  email: z.string().nullable(),
  verified: z.boolean(),
  status: z.enum(['active', 'disabled']),
  version: z.number(),
});
export type AccountProps = {
  session: Session;
  update: (next: Session | null) => void;
  exit: () => void;
};

export function Account({ session, update, exit }: AccountProps) {
  const data = useResource('/me', profile);
  const p = data.value;
  const options = useOptions();
  const [latest, compare] = useState<z.infer<typeof profile>>();
  const [revision, rerender] = useState(0);
  function close() {
    if (busy) return;
    if (latest) data.set(latest);
    compare(undefined);
    edit(undefined);
  }
  const [editing, edit] = useState<'name' | 'display' | 'zone' | 'email'>();
  const [busy, wait] = useState(false),
    [error, fail] = useState(''),
    [status, done] = useState('');
  if (!p) return <LoadState {...data} />;
  const local = session.has_password !== false;
  function button(label: string, field: NonNullable<typeof editing>) {
    return (
      <button
        aria-label={label}
        title={label}
        className={icon}
        onClick={() => {
          fail('');
          done('');
          edit(field);
        }}
      >
        <Pencil size={15} />
      </button>
    );
  }
  async function save(form: HTMLFormElement) {
    if (!p || busy || latest) return;
    wait(true);
    fail('');
    try {
      const saved = await change('PATCH', '/me', session.csrf, profile, {
        ...Object.fromEntries(new FormData(form)),
        version: p.version,
      });
      data.set(saved);
      update({ ...session, display_name: saved.display_name || saved.full_name });
      done('Perfil salvo.');
      edit(undefined);
    } catch (e) {
      fail(explain(e));
      if (axios.isAxiosError(e) && e.response?.status === 409) {
        try {
          compare(await get('/me', profile));
        } catch {
          fail('Não foi possível buscar a versão atual. Seu texto continua aqui.');
        }
      }
    } finally {
      wait(false);
    }
  }
  return (
    <>
      <Group title="Detalhes">
        <Row label="Nome" description="O nome completo associado à sua conta.">
          <span>{p.full_name || 'Não informado'}</span>
          {button('Editar nome', 'name')}
        </Row>
        <Username session={session} update={update} />
        <Row
          label="E-mail"
          description={
            p.verified
              ? 'E-mail verificado'
              : options?.recovery_enabled
                ? 'Adicione um endereço para recuperar o acesso.'
                : 'Verificação de e-mail indisponível nesta instalação.'
          }
        >
          <span>{p.email || 'Não vinculado'}</span>
          {local &&
            options?.recovery_enabled &&
            button(p.email ? 'Alterar e-mail' : 'Adicionar e-mail', 'email')}
        </Row>
        <Row label="Fuso horário" description="Usado para exibir datas e horários.">
          <span>{p.time_zone || 'Padrão do navegador'}</span>
          {button('Editar fuso horário', 'zone')}
        </Row>
      </Group>
      {local && p.verified && options?.recovery_enabled && (
        <Recovery session={session} update={update} />
      )}
      <Group title="Perfil">
        <Row label="Nome de exibição" description="Como você aparece na barra lateral.">
          <span>{p.display_name || p.full_name || 'Minha conta'}</span>
          {button('Editar nome de exibição', 'display')}
        </Row>
        <details className="group">
          <summary className="settings-action list-none">
            <Row label="Status da conta" description="Confira o acesso e as permissões atuais.">
              {p.status === 'active' ? 'Ativa' : 'Desativada'}
              <ChevronDown size={16} className="group-open:rotate-180" />
            </Row>
          </summary>
          <p className="pb-4 text-sm text-muted">
            Permissão nesta instalação · {session.admin ? 'Administrador' : 'Usuário'}
          </p>
        </details>
      </Group>
      <Deletion session={session} update={update} exit={exit} />
      {status && (
        <p role="status" className="mt-3 rounded-xl bg-soft p-3">
          {status}
        </p>
      )}
      {editing === 'email' ? (
        <EmailChange
          session={session}
          update={update}
          close={() => edit(undefined)}
          complete={(message) => {
            done(message);
            edit(undefined);
          }}
        />
      ) : (
        editing && (
          <Dialog title={p.full_name ? 'Editar perfil' : 'Completar perfil'} close={close}>
            <form
              className="grid gap-4 text-sm"
              onSubmit={(e) => {
                e.preventDefault();
                void save(e.currentTarget);
              }}
            >
              <Names key={revision} data={p} focus={editing} />
              {error && (
                <p role="alert" className="text-danger">
                  {error}
                </p>
              )}
              {latest && (
                <div className="grid gap-2 rounded-xl bg-soft p-3 wrap-anywhere">
                  <strong>Perfil salvo em outra aba</strong>
                  <p>
                    {latest.full_name} · {latest.display_name || 'Sem nome de exibição'} ·{' '}
                    {latest.time_zone}
                  </p>
                  <button
                    type="button"
                    className="text-left underline"
                    onClick={() => {
                      data.set(latest);
                      compare(undefined);
                      fail('');
                      rerender((n) => n + 1);
                    }}
                  >
                    Carregar esses dados e descartar minha edição
                  </button>
                  <button
                    type="button"
                    className="text-left underline"
                    onClick={() => {
                      data.set(latest);
                      compare(undefined);
                      fail('');
                    }}
                  >
                    Manter meu texto para revisar antes de salvar
                  </button>
                </div>
              )}
              <div className="flex flex-wrap justify-end gap-3">
                <button type="button" disabled={busy} onClick={close}>
                  Cancelar
                </button>
                <button className={primary} disabled={busy || !!latest}>
                  Salvar perfil
                </button>
              </div>
            </form>
          </Dialog>
        )
      )}
    </>
  );
}
