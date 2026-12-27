import { memo, useEffect, useRef, useState } from 'react';
import Markdown from 'react-markdown';
import gfm from 'remark-gfm';
import { Copy } from 'lucide-react';
import { MessageFiles } from './FileGallery';
import { type Message } from '@shared/api';
import { Dialog, icon } from '@shared/Dialog';

function web(value?: string | null) {
  try {
    if (!value) return;
    const url = new URL(value);
    if (['https:', 'http:'].includes(url.protocol) && !url.username && !url.password)
      return url.href;
  } catch {
    return;
  }
}
function Code({ text }: { text: string }) {
  const [status, setStatus] = useState('Copiar');
  return (
    <div className="my-3 rounded-2xl bg-soft">
      <div className="flex items-center justify-between px-4 text-xs">
        <span>Código</span>
        <button
          className="flex items-center gap-1 py-2"
          onClick={() => {
            void navigator.clipboard.writeText(text).then(
              () => setStatus('Copiado'),
              () => setStatus('Falha ao copiar'),
            );
          }}
        >
          <Copy size={14} />
          {status}
        </button>
      </div>
      <pre className="overflow-x-auto p-4 pt-1 text-sm">
        <code>{text}</code>
      </pre>
    </div>
  );
}
const Bubble = memo(function Bubble({ row }: { row: Message }) {
  const [open, setOpen] = useState(false);
  const { sources, files, activity, model, input, output, estimated_microusd: cost } = row.details;
  if (row.role === 'user')
    return (
      <article className="ml-auto max-w-[88%] rounded-3xl bg-soft px-5 py-3 whitespace-pre-wrap wrap-anywhere">
        {row.text}
        {row.state && row.state !== 'done' && (
          <small className="mt-2 block text-muted">
            {row.state === 'running'
              ? 'Em andamento'
              : row.state === 'failed'
                ? 'A geração falhou'
                : 'Resposta interrompida'}
          </small>
        )}
        {files && <MessageFiles files={files} />}
      </article>
    );
  return (
    <article className="min-w-0 leading-7 wrap-anywhere">
      {row.details.analysis?.map((entry, i) => (
        <details className="my-2 rounded-2xl border border-line p-3 text-sm" key={i}>
          <summary>Análise · {entry.status}</summary>
          <Code text={entry.code} />
        </details>
      ))}
      {activity?.map((a, i) => (
        <p className="text-sm text-muted" key={i}>
          {a.title} · {a.status}
        </p>
      ))}
      <div className="[&_a]:underline [&_blockquote]:border-l-2 [&_blockquote]:pl-4 [&_h1]:text-2xl [&_h2]:text-xl [&_h3]:text-lg [&_li]:ml-5 [&_ol]:list-decimal [&_p]:my-3 [&_table]:block [&_table]:overflow-auto [&_td]:border [&_td]:border-line [&_td]:p-2 [&_th]:p-2 [&_ul]:list-disc">
        <Markdown
          skipHtml
          remarkPlugins={[gfm]}
          components={{
            img: ({ alt }) => <span>{alt}</span>,
            a: ({ href, children }) =>
              web(href) ? (
                <a href={web(href)} target="_blank" rel="noreferrer">
                  {children}
                </a>
              ) : (
                <span>{children}</span>
              ),
            pre: ({ children }) => <>{children}</>,
            code: ({ children, className }) =>
              typeof children === 'string' && (className || children.includes('\n')) ? (
                <Code text={children} />
              ) : (
                <code className="rounded bg-soft px-1 text-sm">{children}</code>
              ),
          }}
        >
          {row.text}
        </Markdown>
      </div>
      {row.details.annotations?.some((a) => a.url) && (
        <nav aria-label="Citações" className="my-2 flex flex-wrap gap-2">
          {row.details.annotations
            .filter((a) => web(a.url))
            .map((a, i) => (
              <a
                key={i}
                href={web(a.url)}
                target="_blank"
                rel="noreferrer"
                title={a.title ?? undefined}
                className="max-w-52 truncate rounded-full bg-soft px-3 text-xs leading-7"
              >
                {i + 1}. {a.title || a.url}
              </a>
            ))}
        </nav>
      )}
      {files && <MessageFiles files={files} />}
      <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
        <button
          className={icon}
          aria-label="Copiar resposta"
          onClick={() => {
            void navigator.clipboard.writeText(row.text).catch(() => undefined);
          }}
        >
          <Copy size={15} />
        </button>
        {!!sources?.length && (
          <button className="rounded-full bg-soft p-2" onClick={() => setOpen(true)}>
            Fontes ({sources.length})
          </button>
        )}
        {model && (
          <span>
            {row.details.simulated ? (
              'Simulação local · sem consumo'
            ) : (
              <>
                {model} · {input} entrada · {output} saída{' '}
                {cost != null ? '· ~US$ ' + (cost / 1e6).toFixed(4) : ''}
              </>
            )}
          </span>
        )}
      </div>
      {open && (
        <Dialog close={() => setOpen(false)} title="Fontes">
          {sources?.map((s, i) => (
            <div key={i} className="border-t border-line py-4">
              {web(s.url) ? (
                <a className="underline" href={web(s.url)} target="_blank" rel="noreferrer">
                  {s.label}
                </a>
              ) : (
                s.label
              )}
              <p className="text-sm text-muted">{s.snippet}</p>
            </div>
          ))}
        </Dialog>
      )}
    </article>
  );
});
export function Messages({
  rows,
  live,
  older,
}: {
  rows: Message[];
  live: string;
  older?: () => void;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const stick = useRef(true);
  useEffect(() => {
    const node = ref.current;
    if (node && stick.current) node.scrollTop = node.scrollHeight;
  }, [rows, live]);
  return (
    <div
      ref={ref}
      id="chat-feed"
      role="log"
      aria-label="Mensagens"
      className="min-h-0 flex-1 overflow-y-auto"
      onScroll={(e) => {
        const n = e.currentTarget;
        stick.current = n.scrollHeight - n.scrollTop - n.clientHeight < 100;
      }}
    >
      <div className="mx-auto grid max-w-3xl grid-cols-1 gap-5 px-4 py-8">
        {older && (
          <button className="mx-auto text-sm underline" onClick={older}>
            Mensagens anteriores
          </button>
        )}
        {rows.map((row) => (
          <Bubble key={row.id} row={row} />
        ))}
        {live && <article className="whitespace-pre-wrap wrap-anywhere">{live}</article>}
      </div>
    </div>
  );
}
