import { originals } from './composer/paste';
import { useState } from 'react';
import { Paperclip, X } from 'lucide-react';
import { icon } from '@shared/Dialog';
import { FileGallery } from './FileGallery';
export function Attachments({
  files,
  restore,
  remove,
  disabled,
}: {
  files: File[];
  restore: (f: File) => void;
  remove: (file: File) => void;
  disabled: boolean;
}) {
  const [selected, setSelected] = useState<number | null>(null);
  return (
    <div className="flex gap-2 overflow-x-auto">
      {files.map((file, i) => (
        <div key={i} className="flex max-w-60 shrink-0 items-center rounded-2xl bg-soft px-2">
          <button
            className="flex min-w-0 items-center gap-2 text-sm"
            type="button"
            onClick={() => setSelected(i)}
          >
            <Paperclip size={16} />
            <span className="truncate">{file.name}</span>
          </button>
          {originals.has(file) && (
            <button
              className="shrink-0 p-1 text-xs underline"
              type="button"
              disabled={disabled}
              onClick={() => restore(file)}
            >
              Voltar ao texto
            </button>
          )}
          <button
            disabled={disabled}
            className={icon}
            aria-label={'Remover ' + file.name}
            type="button"
            onClick={() => remove(file)}
          >
            <X size={15} />
          </button>
        </div>
      ))}
      {selected !== null && (
        <FileGallery files={files} start={selected} close={() => setSelected(null)} />
      )}
    </div>
  );
}
