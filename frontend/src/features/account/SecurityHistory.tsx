import { z } from 'zod';
import { Group, Row } from '../settings/Rows';
import { LoadState } from '../settings/LoadState';
import { useResource } from '../settings/useResource';

const labels: Record<string, string> = {
  login: 'Entrada na conta',
  logout: 'Saída da conta',
  'password.reset': 'Senha redefinida',
  'password.changed': 'Senha alterada',
  'session.revoked': 'Sessão encerrada',
  'sessions.revoked': 'Todas as sessões encerradas',
  'sessions.others_revoked': 'Outras sessões encerradas',
  'session.client_changed': 'Sessão encerrada por mudança de navegador e sistema',
  'identity.linked': 'Provedor vinculado',
  'identity.unlinked': 'Provedor desvinculado',
  'username.changed': 'Nome de usuário alterado',
  'reauth.sessions': 'Identidade confirmada para gerenciar sessões',
  'reauth.username': 'Identidade confirmada para editar o usuário',
  'reauth.identity': 'Identidade confirmada para gerenciar provedores',
  'reauth.deletion': 'Identidade confirmada para revisar exclusão',
};
const events = z.array(z.object({ event: z.string(), created_at: z.string() }));
const date = new Intl.DateTimeFormat('pt-BR', { dateStyle: 'short', timeStyle: 'short' });

export function SecurityHistory() {
  const data = useResource('/me/security-events', events);
  return (
    <Group title="Histórico de segurança">
      <LoadState {...data} />
      {data.value?.length === 0 && (
        <p className="py-3 text-sm text-muted">Nenhuma atividade registrada.</p>
      )}
      {data.value && data.value.length > 0 && (
        <details>
          <summary className="py-3 text-sm">
            Atividade recente · {data.value.length} eventos
          </summary>
          <ul className="divide-y divide-line">
            {data.value.map(({ event, created_at }, i) => (
              <li key={created_at + event + i}>
                <Row
                  label={labels[event] ?? 'Atividade na conta'}
                  description={
                    event === 'session.client_changed'
                      ? 'Se você não reconhece essa mudança, encerre os outros acessos e confira a segurança do provedor.'
                      : undefined
                  }
                >
                  <time dateTime={created_at} className="text-xs text-muted">
                    {date.format(new Date(created_at))}
                  </time>
                </Row>
              </li>
            ))}
          </ul>
        </details>
      )}
    </Group>
  );
}
