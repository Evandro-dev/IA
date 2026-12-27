import { useState } from 'react';
import { z } from 'zod';
import { change, explain, type Session } from '@shared/api';
import { Group, Row } from '../settings/Rows';
import { LoadState } from '../settings/LoadState';
import { useResource } from '../settings/useResource';
const jobs = z
  .object({
    id: z.uuid(),
    state: z.string(),
    failure: z.string().nullable(),
    kind: z.string(),
    attempts: z.number(),
  })
  .array();
export function Maintenance({ session, refresh }: { session: Session; refresh: () => void }) {
  const data = useResource('/tasks/maintenance', jobs);
  const [error, fail] = useState(''),
    [busy, wait] = useState(false);
  async function retry(id: string) {
    wait(true);
    fail('');
    try {
      await change('POST', '/tasks/maintenance/' + id + '/retry', session.csrf, z.unknown(), {});
      data.reload();
      refresh();
    } catch (e) {
      fail(explain(e));
    } finally {
      wait(false);
    }
  }
  return (
    <Group title="Manutenção">
      <LoadState {...data} />
      {data.value?.map((job) => (
        <Row
          key={job.id}
          label={job.kind === 'cleanup' ? 'Limpeza' : 'Captura'}
          description={
            (job.state === 'failed' ? 'Falhou' : 'Pendente') +
            ' · ' +
            job.attempts +
            ' tentativa(s)' +
            (job.failure === 'ai_disabled' ? ' · Provedor indisponível' : '')
          }
        >
          {job.state === 'failed' && (
            <button disabled={busy} className="settings-select" onClick={() => void retry(job.id)}>
              Tentar novamente
            </button>
          )}
        </Row>
      ))}
      {data.value?.length === 0 && <p className="py-4 text-muted">Nenhuma pendência.</p>}
      {error && (
        <p role="alert" className="text-danger">
          {error}
        </p>
      )}
      <button
        className="py-3 underline"
        onClick={() => {
          data.reload();
          refresh();
        }}
      >
        Atualizar pendências
      </button>
    </Group>
  );
}
