import { useState, useEffect, useRef } from 'react';
import {
  getDocument,
  GlobalWorkerOptions,
  type PDFDocumentProxy,
  type RenderTask,
} from 'pdfjs-dist';
import worker from 'pdfjs-dist/build/pdf.worker.min.mjs?url';
import { field } from '@shared/Dialog';
GlobalWorkerOptions.workerSrc = worker;

export function Pdf({ blob }: { blob: Blob }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const [doc, setDoc] = useState<PDFDocumentProxy>();
  const [page, setPage] = useState(1);
  const [scale, setScale] = useState('width');
  const [warning, setWarning] = useState('');
  useEffect(() => {
    let done = false;
    const task = blob.arrayBuffer().then((data) => {
      if (done) return;
      const load = getDocument({
        data,
        enableXfa: false,
        useWorkerFetch: false,
        useWasm: false,
        stopAtErrors: true,
        maxImageSize: 8000000,
      });
      void load.promise
        .then((pdf) => {
          if (!done) setDoc(pdf);
        })
        .catch(() => {
          if (!done) setWarning('PDF indisponível ou protegido.');
        });
      return load;
    });
    return () => {
      done = true;
      void task.then((load) => load?.destroy()).catch(() => undefined);
    };
  }, [blob]);
  useEffect(() => {
    const canvas = ref.current;
    if (!doc || !canvas) return;
    let done = false;
    let render: RenderTask | undefined;
    void doc
      .getPage(page)
      .then(async (source) => {
        if (done) return;
        const initial = source.getViewport({ scale: 1 });
        const width = canvas.parentElement?.clientWidth ?? 540;
        const zoom =
          scale === 'width'
            ? width / initial.width
            : scale === 'page'
              ? Math.min(width / initial.width, (innerHeight * 0.6) / initial.height)
              : Number(scale);
        const view = source.getViewport({
          scale: Math.min(zoom, Math.sqrt(5000000 / (initial.width * initial.height))),
        });
        if (view.width > 8192 || view.height > 8192) throw Error();
        canvas.width = view.width;
        canvas.height = view.height;
        render = source.render({ canvas, viewport: view });
        await render.promise;
        source.cleanup();
      })
      .catch(() => {
        if (!done) setWarning('Não foi possível exibir esta página.');
      });
    return () => {
      done = true;
      render?.cancel();
    };
  }, [doc, page, scale]);
  if (warning) return <p role="alert">{warning}</p>;
  return (
    <>
      <nav className="mb-3 flex flex-wrap items-center gap-3 text-sm" aria-label="Páginas do PDF">
        <button type="button" disabled={page === 1} onClick={() => setPage(page - 1)}>
          Anterior
        </button>
        {doc ? page + ' / ' + doc.numPages : 'Carregando…'}
        <button
          type="button"
          disabled={!doc || page >= doc.numPages}
          onClick={() => setPage(page + 1)}
        >
          Próxima
        </button>
        <select
          className={field + ' max-w-52'}
          aria-label="Zoom do PDF"
          value={scale}
          onChange={(e) => setScale(e.target.value)}
        >
          <option value="width">Ajustar à largura</option>
          <option value="page">Ajustar à página</option>
          {[50, 75, 100, 125, 150, 200, 250, 300].map((n) => (
            <option key={n} value={n / 100}>
              {n}%
            </option>
          ))}
        </select>
      </nav>
      <div className="max-h-[68dvh] overflow-auto">
        <canvas ref={ref} className="mx-auto max-w-none" aria-label={'Página ' + page} />
      </div>
    </>
  );
}
