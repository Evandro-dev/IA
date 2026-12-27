import { detectLanguage, extFromLanguage } from '../language';
export const textLimit = 24000;
const threshold = 64; // Limiar histórico para trechos de código inequívocos.
export const originals = new WeakMap<File, string>();

export function pastedFile(raw: string, existing: number, minCode = threshold) {
  const tooLarge = existing + raw.length > textLimit;
  if (!tooLarge && raw.length < minCode) return;
  const sample = raw.slice(0, 8192);
  const language = detectLanguage(sample);
  const code =
    language !== 'txt' &&
    (/^(?:\s*(?:const |let |var |def |import |export |from |class |interface |function |#!|SELECT |CREATE TABLE |INSERT INTO |UPDATE |<\w+[^>]*>|<\?xml))|=>|[{}][;\s]*$|;\s*$/im.test(
      sample,
    ) ||
      (sample.includes('\n') && language !== 'yaml' && language !== 'javascript') ||
      (language === 'yaml' && (sample.match(/^[\w.-]+:\s+/gm)?.length ?? 0) >= 2));
  if (!tooLarge && !code) return;
  const file = new File([raw], 'trecho.' + extFromLanguage(code ? language : 'txt'), {
    type: 'text/plain',
  });
  originals.set(file, raw);
  return file;
}
