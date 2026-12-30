import { useEffect, useState } from 'react';
import { z } from 'zod';
import { task, get, change, explain, type Task, type Item, type Session } from '@shared/api';
import { primary, field } from '@shared/Dialog';
import type { Projects } from '../projects/useProjects';
export function Tasks({
  project: initial,
  projects,
  session,
}: {
  project?: Item;
  projects: Projects;
  session: Session;
}) {
  const [filter, select] = useState<string>();
  const options =
    initial && !projects.items.some((p) => p.id === initial.id)
      ? [initial, ...projects.items]
      : projects.items;
  const project = filter === undefined ? initial : options.find((p) => p.id === filter);
  const [error, setError] = useState('');
  const [tasks, setTasks] = useState<Task[]>([]);
  const [goal, setGoal] = useState('');
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    void get(
      '/tasks' + (project ? '?project_id=' + project.id : ''),
      task.array(),
      controller.signal,
    )
      .then((rows) => {
        if (!controller.signal.aborted) setTasks(rows);
      })
      .catch((e: unknown) => {
        if (!controller.signal.aborted) setError(explain(e));
      });
    return () => controller.abort();
  }, [project, revision]);
  useEffect(() => {
    if (tasks.some((t) => ['running', 'queued'].includes(t.state))) {
      const timer = setTimeout(() => setRevision((r) => r + 1), 2500);
      return () => clearTimeout(timer);
    }
  }, [tasks]);
  async function update(method: 'PATCH' | 'DELETE' | 'POST', url: string, data?: unknown) {
    try {
      await change(method, url, session.csrf, z.unknown(), data);
      setError('');
      setRevision((r) => r + 1);
      return true;
    } catch (e) {
      setError(explain(e));
      return false;
    }
  }
  return (
    <>
      <label className="mb-4 block text-sm text-muted">
        Projeto das tarefas · até 50 resultados
        <select
          aria-label="Projeto das tarefas"
          className={field}
          value={project?.id ?? ''}
          onChange={(e) => {
            setTasks([]);
            setError('');
            select(e.target.value);
          }}
        >
          <option value="">Todos os projetos</option>
          {options.map((p) => (
            <option key={p.id} value={p.id}>
              {p.title}
            </option>
          ))}
        </select>
      </label>
      {projects.more && (
        <button className="underline" onClick={projects.moreItems}>
          Carregar outros projetos
        </button>
      )}
      {error && <p role="alert">{error}</p>}{' '}
      <p className="my-3 text-sm text-muted">
        O classificador local sugere ferramentas para o objetivo. A avaliação mede a precisão com
        casos de teste. Ambas exigem aprovação e um worker ativo.
      </p>
      <form
        className="grid gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          void update('POST', '/tasks', {
            kind: 'tool_plan',
            goal,
            project_id: project?.id,
          }).then((ok) => {
            if (ok) setGoal('');
          });
        }}
      >
        <input
          className={field}
          placeholder="Objetivo da tarefa"
          aria-label="Objetivo da tarefa"
          required
          maxLength={2000}
          value={goal}
          onChange={(e) => setGoal(e.target.value)}
        />
        <div className="flex flex-wrap gap-3">
          <button className={primary}>Sugerir ferramentas</button>
          <button
            type="button"
            className="text-sm underline"
            onClick={() =>
              void update('POST', '/tasks', { kind: 'policy_eval', project_id: project?.id })
            }
          >
            Avaliar classificador
          </button>
        </div>
      </form>
      {tasks.map((t) => (
        <section key={t.id} className="mt-4 rounded-2xl bg-soft p-4 text-sm wrap-anywhere">
          <strong>{t.goal || 'Avaliação do classificador'}</strong>
          <p className="my-2 text-muted">
            {
              {
                pending: 'Aguardando aprovação',
                queued: 'Na fila',
                running: 'Em andamento',
                cancelled: 'Cancelada',
                failed: 'Falhou',
                done: 'Concluída',
              }[t.state]
            }
          </p>
          {Object.entries({ approve: 'Aprovar', cancel: 'Cancelar', resume: 'Retomar' })
            .filter(([k]) =>
              k === 'approve'
                ? t.state === 'pending'
                : k === 'cancel'
                  ? ['pending', 'queued', 'running'].includes(t.state)
                  : ['failed', 'cancelled'].includes(t.state),
            )
            .map(([action, label]) => (
              <button
                key={action}
                className="mr-4 underline"
                onClick={() => void update('PATCH', '/tasks/' + t.id, { action })}
              >
                {label}
              </button>
            ))}
          {t.result && (
            <details>
              <summary>Resultado</summary>
              <pre className="overflow-auto text-xs">{JSON.stringify(t.result, null, 2)}</pre>
            </details>
          )}
        </section>
      ))}
    </>
  );
}
