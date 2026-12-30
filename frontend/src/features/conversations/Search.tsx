import { useState, useEffect, useRef, useMemo } from 'react';
import { useNavigate } from 'react-router';
import { Dialog, field } from '@shared/Dialog';
import type { Projects } from '@/features/projects/useProjects';
import { useConversationList } from './useConversationList';

export function Search({
  projects,
  revision,
  close,
}: {
  projects: Projects;
  revision: number;
  close: () => void;
}) {
  const [q, set] = useState(''),
    [project, filter] = useState(''),
    [state, scope] = useState('all'),
    [index, select] = useState(0);
  const { rows, busy, error, more, next, retry } = useConversationList(revision, project, q, state);
  const input = useRef<HTMLInputElement>(null);
  const projectTitles = useMemo(
    () => new Map(projects.items.map((p) => [p.id, p.title])),
    [projects.items],
  );
  const go = useNavigate();
  function open(id: string) {
    close();
    void go('/c/' + id);
  }
  useEffect(() => {
    input.current?.focus();
  }, []);
  useEffect(() => {
    select(0);
  }, [q, state, project]);
  useEffect(() => {
    document.getElementById('option-' + index)?.scrollIntoView({ block: 'nearest' });
  }, [index]);
  return (
    <Dialog close={close} title="Pesquisar conversas">
      <input
        className={field}
        ref={input}
        value={q}
        maxLength={160}
        onChange={(e) => set(e.target.value)}
        placeholder="Título ou mensagem"
        aria-label="Pesquisar conversas"
        role="combobox"
        aria-expanded="true"
        aria-controls="results"
        aria-activedescendant={rows[index] ? 'option-' + index : undefined}
        onKeyDown={(e) => {
          if (e.nativeEvent.isComposing || !rows.length) return;
          if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
            e.preventDefault();
            select((index + (e.key === 'ArrowDown' ? 1 : -1) + rows.length) % rows.length);
          }
          if (e.key === 'Enter' && rows[index]) open(rows[index].id);
        }}
      />
      <div className="my-3 flex flex-wrap gap-2 text-sm">
        <select
          aria-label="Filtrar por projeto"
          className="min-w-0 max-w-full rounded-lg bg-soft p-2"
          value={project}
          onChange={(e) => filter(e.target.value)}
        >
          <option value="">Todos os projetos</option>
          {projects.items.map((p) => (
            <option key={p.id} value={p.id}>
              {p.title}
            </option>
          ))}
        </select>
        {projects.more && <button onClick={projects.moreItems}>Mais projetos</button>}
        <select
          aria-label="Estado"
          className="rounded-lg bg-soft p-2"
          value={state}
          onChange={(e) => scope(e.target.value)}
        >
          <option value="all">Todas</option>
          <option value="active">Ativas</option>
          <option value="archived">Arquivadas</option>
        </select>
      </div>
      <p role="status" className="mb-2 text-xs text-muted">
        {busy
          ? 'Pesquisando…'
          : error ||
            (!rows.length ? 'Nenhuma conversa encontrada.' : rows.length + ' conversas carregadas')}
      </p>
      {error && <button onClick={retry}>Tentar novamente</button>}
      <div
        id="results"
        role="listbox"
        aria-label="Conversas"
        className="max-h-[40dvh] overflow-auto"
      >
        {rows.map((c, i) => (
          <div
            role="option"
            id={'option-' + i}
            key={c.id}
            aria-selected={index === i}
            onClick={() => open(c.id)}
            className="cursor-pointer truncate rounded-lg px-3 py-3 hover:bg-soft aria-selected:bg-soft"
          >
            {c.title}
            <p className="text-xs text-muted">
              {[
                c.project_id ? projectTitles.get(c.project_id) : undefined,
                c.archived ? 'Arquivada' : '',
              ]
                .filter(Boolean)
                .join(' · ')}
            </p>
          </div>
        ))}
      </div>
      {more && (
        <button disabled={busy} onClick={next}>
          Carregar mais
        </button>
      )}
    </Dialog>
  );
}
