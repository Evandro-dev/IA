import axios from 'axios';
import { Confirm } from '@shared/Confirm';
import { useState, useEffect } from 'react';
import { z } from 'zod';
import { field, primary } from '@shared/Dialog';
import { change, get, explain, type Chat, type Item, type Session } from '@shared/api';

const entry = z.object({
  key: z.string(),
  text: z.string(),
  version: z.number().int(),
  origin: z.string(),
  updated_at: z.string(),
});
export function MemoryPanel({
  session,
  current,
  project,
}: {
  session: Session;
  current?: Chat;
  project?: Item;
}) {
  const id = current?.id;
  const projectId = current ? current.project_id : project?.id;
  const [scope, setScope] = useState(id ? 'chat' : projectId ? 'project' : 'global');
  const [pending, ask] = useState<z.infer<typeof entry>>();
  const [conflict, compare] = useState<{ saved?: z.infer<typeof entry> }>();
  const [notes, setNotes] = useState<z.infer<typeof entry>[]>([]);
  const [key, setKey] = useState('');
  const [text, setText] = useState('');
  const [version, setVersion] = useState(0);
  const [error, setError] = useState('');
  const [tick, setTick] = useState(0);
  const [busy, setBusy] = useState(false);
  const suffix =
    scope === 'chat' ? '?id=' + id : scope === 'project' ? '?project_id=' + projectId : '';
  function clear() {
    compare(undefined);
    setError('');
    setKey('');
    setText('');
    setVersion(0);
  }
  useEffect(() => {
    const c = new AbortController();
    setNotes([]);
    setError('');
    clear();
    void get('/memory/entries' + suffix, entry.array(), c.signal)
      .then(setNotes)
      .catch((e: unknown) => {
        if (!c.signal.aborted) setError(explain(e));
      });
    return () => c.abort();
  }, [suffix, tick]);
  async function save(remove?: z.infer<typeof entry>) {
    setBusy(true);
    try {
      await change(
        remove ? 'DELETE' : 'PUT',
        '/memory/' +
          (remove?.key ?? key) +
          suffix +
          (remove ? (suffix ? '&' : '?') + 'version=' + remove.version : ''),
        session.csrf,
        z.unknown(),
        remove ? undefined : { text, version },
      );
      setTick((n) => n + 1);
    } catch (e) {
      setError(explain(e));
      if (axios.isAxiosError(e) && e.response?.status === 409) {
        try {
          const latest = await get('/memory/entries' + suffix, entry.array());
          setNotes(latest);
          if (!remove) compare({ saved: latest.find((n) => n.key === key) });
        } catch {
          setError('Não foi possível comparar versões. Seu texto foi mantido.');
        }
      }
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="grid gap-3 text-sm">
      {pending && (
        <Confirm
          title="Excluir memória?"
          detail="Mensagens anteriores e backups podem conter cópias."
          action="Excluir memória"
          close={() => ask(undefined)}
          accept={() => {
            void save(pending);
            ask(undefined);
          }}
        />
      )}
      <h3 className="font-semibold">Memórias manuais</h3>
      <p className="text-muted">
        Conversas têm prioridade sobre o projeto e a conta para a mesma chave. Memórias relevantes
        podem ser enviadas ao modelo real quando ativado. Evite dados sensíveis.
      </p>
      <select
        className={field}
        aria-label="Escopo de memória"
        disabled={busy}
        value={scope}
        onChange={(e) => setScope(e.target.value)}
      >
        <option value="global">Minha conta</option>
        {projectId && <option value="project">Projeto atual</option>}
        {id && <option value="chat">Esta conversa</option>}
      </select>
      <form
        className="grid gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          void save();
        }}
      >
        <input
          required
          pattern="[a-zA-Z0-9_\-]+"
          maxLength={60}
          className={field}
          aria-label="Chave"
          placeholder="Chave, por exemplo idioma"
          disabled={busy || !!conflict || version > 0}
          value={key}
          onChange={(e) => setKey(e.target.value)}
        />
        <textarea
          required
          disabled={busy}
          rows={4}
          maxLength={2000}
          className={field}
          aria-label="Conteúdo da memória"
          placeholder="O que deve ser lembrado?"
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
        <p className="text-xs text-muted">
          Use o prefixo sempre_ para incluir uma preferência mesmo sem palavras em comum.
        </p>
        {conflict && (
          <section className="rounded-xl bg-soft p-3 wrap-anywhere" role="status">
            <strong>
              {conflict.saved ? 'Versão atual no servidor' : 'Esta memória foi removida.'}
            </strong>
            <p className="my-2 whitespace-pre-wrap">{conflict.saved?.text}</p>
            <p>Compare com seu texto acima. Nada foi gravado.</p>
            <button
              type="button"
              className="mt-2 underline"
              onClick={() => {
                setVersion(conflict.saved?.version ?? 0);
                compare(undefined);
                setError('');
              }}
            >
              {conflict.saved
                ? 'Editar a partir desta versão com meu texto'
                : 'Preparar nova memória com meu texto'}
            </button>
          </section>
        )}
        <button disabled={busy || !!conflict} className={primary}>
          {version ? 'Atualizar memória' : 'Salvar memória'}
        </button>
        {(version > 0 || conflict) && (
          <button type="button" disabled={busy} onClick={clear}>
            Cancelar edição
          </button>
        )}
      </form>
      {error && <p role="alert">{error}</p>}
      {notes.map((n) => (
        <article key={n.key} className="rounded-2xl bg-soft p-3 wrap-anywhere">
          <strong>{n.key}</strong>
          <small>
            {' '}
            · v{n.version} · {new Date(n.updated_at).toLocaleDateString('pt-BR')}
          </small>
          <p className="my-2 whitespace-pre-wrap">{n.text}</p>
          <button
            className="mr-4 underline"
            disabled={busy}
            onClick={() => {
              compare(undefined);
              setError('');
              setKey(n.key);
              setText(n.text);
              setVersion(n.version);
            }}
          >
            Editar
          </button>
          <button className="underline" disabled={busy} onClick={() => ask(n)}>
            Excluir
          </button>
        </article>
      ))}
    </section>
  );
}
