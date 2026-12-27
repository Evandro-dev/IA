import { Confirm } from '@shared/Confirm';
import { useState } from 'react';
import { z } from 'zod';
import { change, explain, type Attachment, type Session } from '@shared/api';
import { MessageFiles } from './chat/FileGallery';

import { usage, size, type Category } from './library/storageReport';
import { useResource } from './settings/useResource';
import { LoadState } from './settings/LoadState';
const labels: Record<string, string> = {
  temporary: 'Temporário',
  permanent: 'Permanente na conversa',
  library: 'Biblioteca',
  project: 'Projeto',
};
export function Library({
  session,
  attach,
  projectId,
  category,
}: {
  session: Session;
  attach?: (f: Attachment) => void;
  category?: Category;
  projectId?: string;
}) {
  const [removeId, ask] = useState('');
  const [offset, setOffset] = useState(0);
  const page = useResource(
    '/files/storage/usage?offset=' + offset + (category ? '&category=' + category : ''),
    usage,
  );
  const data = page.value;
  const [busy, wait] = useState(false);
  const [error, setError] = useState('');
  const [status, done] = useState('');
  async function update(path: string, remove = false, project?: string) {
    if (busy) return;
    wait(true);
    done('');
    setError('');
    try {
      await change(
        remove ? 'DELETE' : 'POST',
        path,
        session.csrf,
        z.unknown(),
        remove ? undefined : { project_id: project },
      );
      if (remove && offset && data?.files.length === 1) setOffset(offset - 50);
      else page.reload();
      done(
        remove
          ? 'Remoção do vínculo solicitada. Acompanhe a limpeza em Armazenamento.'
          : project
            ? 'Arquivo mantido no projeto.'
            : 'Arquivo mantido na biblioteca.',
      );
    } catch (e) {
      setError(explain(e));
    } finally {
      wait(false);
    }
  }
  return (
    <section className="grid gap-3 text-sm">
      {removeId && (
        <Confirm
          title="Excluir vínculo?"
          detail={
            'Você removerá o vínculo de “' +
            (data?.files.find((f) => f.id === removeId)?.name ?? 'arquivo') +
            '”. O conteúdo só será removido se não houver outro vínculo válido.'
          }
          action="Excluir vínculo"
          close={() => ask('')}
          accept={() => {
            void update('/files/' + removeId, true);
            ask('');
          }}
        />
      )}
      {!category && <h3 className="font-semibold">Arquivos locais</h3>}
      <button className="w-fit underline" disabled={page.loading || busy} onClick={page.reload}>
        Atualizar arquivos
      </button>
      <LoadState {...page} />
      {error && (
        <p role="alert" className="text-danger">
          {error}
        </p>
      )}
      {status && <p role="status">{status}</p>}
      {data?.files.map((f) => (
        <article className="border-t border-line py-2" key={f.id}>
          <p className="text-xs text-muted">
            {labels[f.state]} · {size(f.size)}{' '}
            {f.expires_at && '· Expira em ' + new Date(f.expires_at).toLocaleString('pt-BR')}
          </p>
          {f.remote_expires_at && (
            <p className="text-xs text-muted">
              Cópia na OpenAI · expiração prevista em{' '}
              {new Date(f.remote_expires_at).toLocaleString('pt-BR')}. A cópia local é independente.
            </p>
          )}
          <MessageFiles files={[f]} />
          <div className="flex flex-wrap gap-3 text-xs underline">
            {f.state !== 'library' && (
              <button disabled={busy} onClick={() => void update('/files/' + f.id + '/keep')}>
                Manter na biblioteca
              </button>
            )}
            {projectId && f.project_id !== projectId && (
              <button
                disabled={busy}
                onClick={() => void update('/files/' + f.id + '/keep', false, projectId)}
              >
                Manter no projeto
              </button>
            )}
            {attach && (f.state === 'library' || (f.project_id === projectId && !!projectId)) && (
              <button onClick={() => attach(f)}>Anexar ao chat</button>
            )}
            <button disabled={busy} onClick={() => ask(f.id)}>
              Excluir vínculo
            </button>
          </div>
        </article>
      ))}
      {data && !data.files.length && <p className="text-muted">Nenhum arquivo nesta página.</p>}
      {offset > 0 && (
        <button disabled={busy || page.loading} onClick={() => setOffset(offset - 50)}>
          Anterior
        </button>
      )}
      {data?.has_more && (
        <button disabled={busy || page.loading} onClick={() => setOffset(offset + 50)}>
          Próxima página
        </button>
      )}
    </section>
  );
}
