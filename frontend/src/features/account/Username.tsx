import { useEffect, useState, type SubmitEvent } from 'react';
import { useLocation, useNavigate } from 'react-router';
import { Pencil } from 'lucide-react';
import axios from 'axios';
import { z } from 'zod';
import { readSessionJson, removeSessionValue, writeSessionJson } from '@shared/storage';
import { change, explain, identity } from '@shared/api';
import { Dialog, field, icon, primary } from '@shared/Dialog';
import { Password } from '../auth/Fields';
import { start } from '../auth/providerFlow';
import { Row } from '../settings/Rows';
import type { AccountProps } from './Account';

const valid = /^[a-z0-9][a-z0-9_.-]{1,18}[a-z0-9]$/;
const provider: Record<string, string> = {
  google: 'Google',
  microsoft: 'Microsoft',
  github: 'GitHub',
};

export function Username({ session, update }: Pick<AccountProps, 'session' | 'update'>) {
  const { hash } = useLocation();
  const go = useNavigate();
  const social = session.has_password === false;
  const draft = 'orion:username:' + (session.id ?? session.username);
  const verified = social && hash === '#username-verified';
  const [open, edit] = useState(false);
  const [busy, wait] = useState(false);
  const [error, fail] = useState('');
  const [saved, done] = useState(false);
  const [value, type] = useState(() =>
    verified ? readSessionJson(draft, z.string().regex(valid), '') : '',
  );
  useEffect(() => {
    removeSessionValue(draft);
  }, [draft]);
  const unchanged = value === session.username.toLowerCase();
  const ready = valid.test(value) && !unchanged;
  const needsProvider = social && !verified;
  function resetProof() {
    if (verified) void go('/settings/account', { replace: true });
  }
  function close() {
    if (busy) return;
    edit(false);
    resetProof();
  }
  async function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy || !ready) return;
    const data = new FormData(event.currentTarget);
    wait(true);
    fail('');
    try {
      if (needsProvider) {
        writeSessionJson(draft, value);
        await start(session.method ?? '', session.csrf, 'verify_username');
        return;
      }
      let csrf = session.csrf;
      if (!social) {
        const current = await change('POST', '/auth/reauthenticate', csrf, identity, {
          purpose: 'username',
          password: data.get('password'),
        });
        update(current);
        csrf = current.csrf;
      }
      const next = await change('PATCH', '/me/username', csrf, identity, {
        username: value,
        confirm: true,
      });
      update(next);
      edit(false);
      resetProof();
      done(true);
    } catch (e) {
      removeSessionValue(draft);
      if (verified && axios.isAxiosError(e) && e.response?.status === 403) {
        edit(true);
        resetProof();
      }
      fail(explain(e));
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
            'Seu nome de usuário exclusivo no Orion.'
          )
        }
      >
        <span className="min-w-0 wrap-anywhere">@{session.username}</span>
        <button
          type="button"
          aria-label="Editar nome de usuário"
          title="Editar nome de usuário"
          className={icon}
          onClick={() => {
            fail('');
            done(false);
            type(valid.test(session.username) ? session.username : '');
            edit(true);
          }}
        >
          <Pencil size={15} />
        </button>
      </Row>
      {(open || verified) && (
        <Dialog title="Editar nome de usuário" close={close}>
          <form className="grid gap-4 text-sm" onSubmit={(e) => void submit(e)}>
            <p className="rounded-xl bg-soft px-4 py-3 leading-5">
              Você só poderá mudar o nome novamente em 30 dias.{' '}
              {social
                ? 'Você continuará entrando com o mesmo provedor.'
                : 'O nome anterior deixará de funcionar para entrar.'}
            </p>
            <div>
              <label htmlFor="new-username" className="font-medium">
                Nome de usuário
              </label>
              <p className="my-1 text-xs text-muted" id="username-help">
                Use de 3 a 20 letras minúsculas, números, pontos, sublinhados ou hífens. Comece e
                termine com letra ou número.
              </p>
              <div className="relative">
                <span aria-hidden className="absolute top-1/2 left-3 -translate-y-1/2 text-muted">
                  @
                </span>
                <input
                  id="new-username"
                  name="username"
                  data-initial-focus="true"
                  aria-describedby="username-help"
                  required
                  minLength={3}
                  maxLength={20}
                  className={field + ' pl-8'}
                  value={value}
                  onChange={(e) => {
                    type(e.target.value.toLowerCase().replace(/^@/, ''));
                    fail('');
                  }}
                  autoComplete="off"
                  autoCapitalize="none"
                  spellCheck={false}
                />
              </div>
            </div>
            {!social && <Password label="Confirme sua senha" />}
            {error && (
              <p role="alert" className="text-danger">
                {error}
              </p>
            )}
            <div className="flex flex-wrap justify-end gap-3">
              <button
                type="button"
                className="rounded-full border border-line px-4 py-2"
                disabled={busy}
                onClick={close}
              >
                Cancelar
              </button>
              <button className={primary} disabled={busy || !ready}>
                {busy
                  ? 'Aguarde…'
                  : needsProvider
                    ? 'Continuar com ' + (provider[session.method ?? ''] ?? 'o provedor')
                    : 'Alterar nome de usuário'}
              </button>
            </div>
          </form>
        </Dialog>
      )}
    </>
  );
}
