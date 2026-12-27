import { Unzip, UnzipInflate } from 'fflate';
const invalid = () => new Error('Prévia indisponível para este documento ou tamanho.');
function xml(raw: string) {
  if (/<!DOCTYPE|<!ENTITY|<\?xml-stylesheet/i.test(raw)) throw invalid();
  const doc = new DOMParser().parseFromString(raw, 'application/xml');
  if (doc.querySelector('parsererror')) throw invalid();
  return doc;
}
export async function office(blob: Blob, word: boolean) {
  const allowed = word
    ? ['word/document.xml']
    : ['xl/sharedStrings.xml', 'xl/worksheets/sheet1.xml'];
  const parts = new Map<string, string>();
  let expanded = 0,
    entries = 0;
  const zip = new Unzip((file) => {
    if (++entries > 1500) throw invalid();
    if (!allowed.includes(file.name)) return;
    const decoder = new TextDecoder('utf-8', { fatal: true });
    let raw = '';
    file.ondata = (error, chunk, final) => {
      if (error) throw invalid();
      expanded += chunk.byteLength;
      if (expanded > 3 * 1024 * 1024) throw invalid();
      raw += decoder.decode(chunk, { stream: !final });
      if (final) parts.set(file.name, raw);
    };
    file.start();
  });
  zip.register(UnzipInflate);
  const data = new Uint8Array(await blob.arrayBuffer());
  for (let i = 0; i < data.length; i += 2048)
    zip.push(data.subarray(i, i + 2048), i + 2048 >= data.length);
  if (word) {
    const doc = xml(parts.get('word/document.xml') ?? '');
    return Array.from(doc.getElementsByTagNameNS('*', 'p'))
      .slice(0, 1500)
      .map((p) => p.textContent)
      .join('\n')
      .slice(0, 120000);
  }
  const shared = parts.get('xl/sharedStrings.xml');
  const strings = shared
    ? Array.from(xml(shared).getElementsByTagNameNS('*', 'si'), (el) => el.textContent)
    : [];
  const sheet = xml(parts.get('xl/worksheets/sheet1.xml') ?? '');
  return Array.from(sheet.getElementsByTagNameNS('*', 'row'))
    .slice(0, 200)
    .map((row) => {
      const columns: string[] = [];
      for (const cell of Array.from(row.getElementsByTagNameNS('*', 'c')).slice(0, 32)) {
        const letters = cell.getAttribute('r')?.match(/^[A-Z]+/)?.[0];
        const i = letters
          ? [...letters].reduce((n, l) => 26 * n + l.charCodeAt(0) - 64, 0) - 1
          : columns.length;
        if (i >= 32) continue;
        const value =
          cell.getElementsByTagNameNS('*', 'v')[0]?.textContent ??
          cell.getElementsByTagNameNS('*', 't')[0]?.textContent ??
          '';
        columns[i] = (cell.getAttribute('t') === 's' ? (strings[Number(value)] ?? '') : value)
          .replace(/[\r\n\t]/g, ' ')
          .slice(0, 240);
      }
      return columns.join('\t');
    })
    .join('\n');
}
