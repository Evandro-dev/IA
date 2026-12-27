import { lazy, Suspense, useEffect, useState } from 'react';
import { ChevronLeft, ChevronRight, Download, Eye, ZoomIn, ZoomOut } from 'lucide-react';
import { base, type Attachment } from '@shared/api';
import { Dialog, icon } from '@shared/Dialog';

const Pdf = lazy(() => import('./preview/Pdf').then((m) => ({ default: m.Pdf })));
const TextPreview = lazy(() =>
  import('./preview/TextPreview').then((m) => ({ default: m.TextPreview })),
);
type Asset = File | Attachment;

function contentUrl(file: Attachment) {
  return base + '/files/' + file.id + '/content';
}

async function previewBlob(file: Asset, binary: boolean, signal: AbortSignal) {
  const limit = binary ? 16 * 1024 ** 2 : 128 * 1024;
  if (file instanceof File) {
    if (binary && file.size > limit) throw new Error('Arquivo muito grande para prévia.');
    return file.slice(0, limit);
  }
  const response = await fetch(contentUrl(file), { signal });
  if (!response.ok || !response.body) throw new Error('Arquivo indisponível ou expirado.');
  const parts: Uint8Array<ArrayBuffer>[] = [];
  let remaining = limit;
  for await (const chunk of response.body) {
    if (binary && chunk.length > remaining) throw new Error('Arquivo muito grande para prévia.');
    parts.push(chunk.slice(0, remaining));
    remaining -= chunk.length;
    if (!binary && remaining <= 0) break;
  }
  return new Blob(parts);
}

function Preview({ file }: { file: Asset }) {
  const [pdf, setPdf] = useState<Blob>();
  const [imageUrl, setImageUrl] = useState('');
  const [zoom, setZoom] = useState(false);
  const [text, setText] = useState('Carregando…');
  const [local, setLocal] = useState('');
  useEffect(() => {
    const controller = new AbortController();
    const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(30000)]);
    const url = file instanceof File ? URL.createObjectURL(file) : '';
    if (url) setLocal(url);
    let src = '';
    const ext = file.name.split('.').pop()?.toLowerCase();
    const image = ext && ['jpg', 'jpeg', 'png', 'gif', 'webp'].includes(ext);
    const office = ext === 'docx' || ext === 'xlsx';
    if (ext === 'doc' || ext === 'xls') {
      setText('Baixe o documento para abri-lo em um leitor compatível.');
    } else {
      void previewBlob(file, Boolean(image || office || ext === 'pdf'), signal)
        .then(async (blob) => {
          if (signal.aborted) return;
          if (ext === 'pdf') setPdf(blob);
          else if (office) {
            const { office: read } = await import('./preview/office');
            const value = await read(blob, ext === 'docx');
            if (!signal.aborted) setText(value);
          } else if (image) {
            src = URL.createObjectURL(
              blob.slice(0, blob.size, 'image/' + (ext === 'jpg' ? 'jpeg' : ext)),
            );
            setImageUrl(src);
          } else {
            const content = await blob.text();
            if (!signal.aborted) setText(content.includes('\0') ? 'Prévia indisponível.' : content);
          }
        })
        .catch((e: unknown) => {
          if (!controller.signal.aborted)
            setText(e instanceof Error && e.name === 'Error' ? e.message : 'Prévia indisponível.');
        });
    }
    return () => {
      controller.abort();
      if (src) URL.revokeObjectURL(src);
      if (url) URL.revokeObjectURL(url);
    };
  }, [file]);
  return (
    <>
      {pdf ? (
        <Suspense fallback={<p>Carregando PDF…</p>}>
          <Pdf blob={pdf} />
        </Suspense>
      ) : imageUrl ? (
        <>
          <button
            type="button"
            className="mb-2 flex items-center gap-2 text-sm"
            onClick={() => setZoom(!zoom)}
          >
            {zoom ? <ZoomOut size={16} /> : <ZoomIn size={16} />}
            {zoom ? 'Ajustar à janela' : 'Ampliar'}
          </button>
          <div className="max-h-[72dvh] overflow-auto">
            <img
              className={zoom ? 'w-[200%] max-w-none' : 'mx-auto max-h-[72dvh]'}
              src={imageUrl}
              alt={file.name}
              onError={() => {
                setImageUrl('');
                setText('Imagem inválida.');
              }}
            />
          </div>
        </>
      ) : (
        <Suspense fallback={<p>Carregando…</p>}>
          <TextPreview name={file.name} value={text} />
        </Suspense>
      )}
      <a
        href={file instanceof File ? local || undefined : contentUrl(file)}
        download={file.name}
        className="mt-6 inline-block underline"
      >
        Baixar arquivo
      </a>
    </>
  );
}

export function FileGallery({
  files,
  start,
  close,
}: {
  files: Asset[];
  start: number;
  close: () => void;
}) {
  const [index, setIndex] = useState(start);
  const file = files[index];
  function step(by: number) {
    setIndex((i) => (i + by + files.length) % files.length);
  }
  if (!file) return null;
  return (
    <Dialog
      side="right"
      title={file.name}
      close={close}
      onKeyDown={(e) => {
        if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
          e.preventDefault();
          step(e.key === 'ArrowLeft' ? -1 : 1);
        }
      }}
    >
      <Preview key={index} file={file} />
      {files.length > 1 && (
        <nav className="mt-3 flex items-center justify-center gap-4" aria-label="Anexos">
          <button
            type="button"
            className={icon}
            aria-label="Arquivo anterior"
            onClick={() => step(-1)}
          >
            <ChevronLeft />
          </button>
          <span aria-live="polite">
            {index + 1} de {files.length}
          </span>
          <button
            type="button"
            className={icon}
            aria-label="Próximo arquivo"
            onClick={() => step(1)}
          >
            <ChevronRight />
          </button>
        </nav>
      )}
    </Dialog>
  );
}

export function MessageFiles({ files }: { files: Attachment[] }) {
  const [selected, setSelected] = useState<number | null>(null);
  return (
    <>
      {files.map((f, i) => (
        <div
          key={f.id}
          className="my-2 flex items-center gap-2 rounded-xl border border-line p-2 text-sm"
        >
          <button
            type="button"
            aria-label={'Visualizar ' + f.name}
            className="flex min-w-0 flex-1 items-center gap-2"
            onClick={() => setSelected(i)}
          >
            <Eye className="shrink-0" size={16} />
            <span className="truncate">{f.name}</span>
          </button>
          <a className={icon} aria-label={'Baixar ' + f.name} href={contentUrl(f)}>
            <Download size={18} />
          </a>
        </div>
      ))}
      {selected !== null && (
        <FileGallery files={files} start={selected} close={() => setSelected(null)} />
      )}
    </>
  );
}
