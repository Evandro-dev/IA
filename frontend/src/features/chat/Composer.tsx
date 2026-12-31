import { ComposerTools } from './composer/ComposerTools';
import { attachmentError } from './composer/attachments';
import type { ModeControl } from '../settings/useResponseMode';
import { useRef, useState, useSyncExternalStore } from 'react';
import { ArrowUp, Square } from 'lucide-react';
import { icon } from '@shared/Dialog';
import type { ReusableFile, Capabilities, Tool } from '@shared/api';
import { composerStore, setComposerText } from './composer/composerStore';
import { Dictation } from './Dictation';
import { Attachments } from './Attachments';
import { pastedFile, textLimit, originals } from './composer/paste';
interface Props {
  modeControl: ModeControl;
  reuse: ReusableFile[];
  unselect: (id: string) => void;
  caps?: Capabilities;
  busy: boolean;
  waiting: boolean;
  cancel: () => void;
  submit: (files: File[], tools: Tool[]) => Promise<boolean>;
}
export function Composer({
  reuse,
  unselect,
  caps,
  busy,
  waiting,
  cancel,
  submit,
  modeControl,
}: Props) {
  const { text, selectedMode } = useSyncExternalStore(composerStore.subscribe, composerStore.get);
  const [tools, setTools] = useState<Tool[]>([]);
  const [files, setFiles] = useState<File[]>([]);
  const [error, setError] = useState('');
  const input = useRef<HTMLInputElement>(null);
  const editor = useRef<HTMLTextAreaElement>(null);
  function add(batch: File[]) {
    if (busy) return false;
    const all = [...files, ...batch];
    const problem = attachmentError(all, reuse, caps?.max_mb ?? 64);
    setError(problem);
    if (problem) return false;
    setFiles(all);
    return true;
  }
  function send() {
    if (waiting || busy || (!text.trim() && !files.length && !reuse.length)) return;
    if (text.length > textLimit) {
      setError(
        'O texto supera o limite de 24.000 caracteres. Reduza ou anexe o trecho antes de enviar.',
      );
      return;
    }
    const active = tools.filter((tool) => caps?.enabled && caps[tool]);
    const problem = attachmentError(
      files,
      reuse,
      caps?.max_mb ?? 64,
      active.includes('code') ? null : caps?.max_document_bytes,
    );
    setError(problem);
    if (problem) return;
    void submit(files, active).then((ok) => {
      if (ok) {
        setFiles([]);
        setComposerText('');
      }
    });
  }
  return (
    <form
      id="chat-form"
      className="relative mx-auto w-full max-w-3xl rounded-[28px] border border-line bg-panel p-3 shadow-[0_4px_22px_#0000000d] focus-within:border-muted"
      onSubmit={(e) => {
        e.preventDefault();
        send();
      }}
      onDragOver={(e) => e.preventDefault()}
      onDrop={(e) => {
        e.preventDefault();
        add(Array.from(e.dataTransfer.files));
      }}
    >
      <input
        hidden
        type="file"
        multiple
        ref={input}
        id="file-input"
        onChange={(e) => {
          add(Array.from(e.target.files ?? []));
          e.target.value = '';
        }}
      />
      {reuse.map((f) => (
        <button
          key={f.id}
          type="button"
          disabled={busy}
          className="rounded-full bg-soft px-3 py-1 text-sm"
          onClick={() => {
            setError('');
            unselect(f.id);
          }}
        >
          {f.name} ×
        </button>
      ))}
      <Attachments
        restore={(file) => {
          const original = originals.get(file);
          if (original === undefined) return;
          const position = editor.current?.selectionStart ?? text.length;
          setComposerText(text.slice(0, position) + original + text.slice(position));
          setFiles(files.filter((f) => f !== file));
          editor.current?.focus();
          setError(
            text.length + original.length > textLimit
              ? 'Texto restaurado acima de 24.000 caracteres. Reduza ou anexe o texto antes de enviar.'
              : '',
          );
        }}
        files={files}
        remove={(f) => {
          setError('');
          setFiles(files.filter((x) => x !== f));
        }}
        disabled={busy}
      />
      {error && (
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
      )}
      <textarea
        id="user-input"
        aria-label="Mensagem para o assistente"
        placeholder="Pergunte alguma coisa..."
        rows={2}
        ref={editor}
        maxLength={Math.max(textLimit, text.length)}
        readOnly={busy}
        className="block max-h-[35dvh] min-h-16 w-full field-sizing-content resize-none px-2 py-1 text-base outline-none placeholder:text-muted"
        value={text}
        onChange={(e) => {
          setComposerText(e.target.value);
          setError('');
        }}
        onKeyDown={(e) => {
          if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
            e.preventDefault();
            send();
          }
        }}
        onPaste={(e) => {
          if (busy) {
            e.preventDefault();
            return;
          }
          const incoming = Array.from(e.clipboardData.files);
          if (incoming.length) {
            add(incoming);
            e.preventDefault();
            return;
          }
          const raw = e.clipboardData.getData('text/plain');
          const area = e.currentTarget;
          const file = pastedFile(raw, text.length - (area.selectionEnd - area.selectionStart));
          if (!file) return;
          if (add([file])) {
            e.preventDefault();
            return;
          }
          // A native paste would be truncated by maxlength. Preserve the entire draft.
          const merged = text.slice(0, area.selectionStart) + raw + text.slice(area.selectionEnd);
          if (merged.length > textLimit) {
            setComposerText(merged);
            e.preventDefault();
            setError('Sem espaço para outro anexo. Todo o texto foi mantido no rascunho.');
          }
        }}
      />
      {text.length > textLimit && (
        <button
          type="button"
          className="text-sm underline"
          onClick={() => {
            const file = pastedFile(text, 0);
            if (file && add([file])) setComposerText('');
          }}
        >
          Anexar texto completo
        </button>
      )}
      <div className="flex flex-wrap items-center gap-1">
        <ComposerTools
          {...{ modeControl, selectedMode, tools, setTools, caps, busy }}
          attach={() => input.current?.click()}
        />
        <span className="flex-1" />
        <Dictation
          offline={!caps?.enabled || caps.provider !== 'openai'}
          disabled={busy}
          append={(s) => setComposerText(text + ' ' + s)}
        />
        {busy ? (
          <button
            className={icon + ' bg-accent text-inverse hover:bg-accent!'}
            aria-label="Interromper"
            type="button"
            onClick={cancel}
          >
            <Square size={16} fill="currentColor" />
          </button>
        ) : (
          <button
            id="submit"
            aria-label="Enviar mensagem"
            type="submit"
            disabled={waiting || (!text.trim() && !files.length && !reuse.length)}
            className="grid size-10 place-items-center rounded-full bg-accent text-inverse disabled:opacity-40"
          >
            <ArrowUp size={21} />
          </button>
        )}
      </div>
    </form>
  );
}
