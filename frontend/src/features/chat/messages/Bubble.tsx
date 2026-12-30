import { memo, useState } from 'react';
import Markdown from 'react-markdown';
import gfm from 'remark-gfm';
import { MessageFiles } from '../FileGallery';
import type { Message } from '@shared/api';
import { Dialog } from '@shared/Dialog';
import { webUrl } from '@shared/security/safeUrl';
import { CopyButton } from './CopyButton';

function Code({ text }: { text: string }) {
  return (
    <div className="my-3 rounded-2xl bg-soft">
      <div className="flex items-center justify-between px-4 text-xs">
        <span>Código</span>
        <CopyButton text={text} code />
      </div>
      <pre className="overflow-x-auto p-4 pt-1 text-sm">
        <code>{text}</code>
      </pre>
    </div>
  );
}
export const Bubble = memo(function Bubble({ row }: { row: Message }) {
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
              webUrl(href) ? (
                <a href={webUrl(href)} target="_blank" rel="noopener noreferrer">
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
            .filter((a) => webUrl(a.url))
            .map((a, i) => (
              <a
                key={i}
                href={webUrl(a.url)}
                target="_blank"
                rel="noopener noreferrer"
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
        <CopyButton text={row.text} />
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
              {webUrl(s.url) ? (
                <a
                  className="underline"
                  href={webUrl(s.url)}
                  target="_blank"
                  rel="noopener noreferrer"
                >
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
