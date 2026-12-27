import Markdown from 'react-markdown';
import gfm from 'remark-gfm';
import { languageFromFilename, displayLanguageName } from '../language';

function records(text: string, separator: string) {
  const rows: string[][] = [];
  let row: string[] = [],
    cell = '',
    quoted = false;
  for (let i = 0; i <= text.length && rows.length < 200; i++) {
    const c = text[i];
    if (c === '"') {
      if (quoted && text[i + 1] === '"') {
        cell += '"';
        i++;
      } else quoted = !quoted;
    } else if (c === undefined || (!quoted && (c === separator || c === '\n'))) {
      if (row.length < 32) row.push(cell.trimEnd().slice(0, 240));
      cell = '';
      if (c !== separator) {
        rows.push(row);
        row = [];
      }
    } else cell += c;
  }
  return rows;
}
export function TextPreview({ value, name }: { value: string; name: string }) {
  const ext = name.split('.').at(-1)?.toLowerCase();
  if (ext === 'csv' || ext === 'tsv' || ext === 'xlsx')
    return (
      <div className="max-h-[68dvh] overflow-auto text-xs">
        <p className="mb-2 text-muted">
          Prévia limitada a 200 linhas e 32 colunas{ext === 'xlsx' ? ' da primeira planilha' : ''}.
          Valores salvos, sem executar fórmulas.
        </p>
        <table className="border-collapse">
          <tbody>
            {records(
              value,
              ext === 'csv' ? (value.split('\n')[0]?.includes(';') ? ';' : ',') : '\t',
            ).map((row, i) => (
              <tr key={i}>
                {row.map((cell, j) => (
                  <td key={j} className="max-w-80 border border-line p-2 wrap-anywhere">
                    {cell}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  if (ext === 'md')
    return (
      <div className="max-h-[70dvh] overflow-auto wrap-anywhere [&_h1]:text-xl [&_h2]:text-lg [&_li]:list-inside [&_li]:list-disc [&_p]:my-3 [&_pre]:overflow-auto [&_pre]:bg-soft [&_pre]:p-3">
        <Markdown
          skipHtml
          remarkPlugins={[gfm]}
          components={{
            img: ({ alt }) => <span>{alt}</span>,
            a: ({ children }) => <span>{children}</span>,
          }}
        >
          {value}
        </Markdown>
      </div>
    );
  const lang = languageFromFilename(name);
  let text = value;
  if (ext === 'json') {
    try {
      text = JSON.stringify(JSON.parse(value), null, 2);
    } catch {
      text = value;
    }
  }
  return (
    <>
      <p className="mb-2 text-xs text-muted">
        {ext === 'docx'
          ? 'Texto do documento · até 1.500 parágrafos'
          : lang
            ? displayLanguageName(lang)
            : 'Texto'}{' '}
        · Prévia parcial, sem execução
      </p>
      <pre className="max-h-[72dvh] overflow-auto whitespace-pre-wrap break-all text-xs">
        <code>{text}</code>
      </pre>
    </>
  );
}
