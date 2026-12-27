import { modes, type ModeControl } from '../settings/useResponseMode';
import { useRef, useState, useSyncExternalStore } from 'react';
import { ArrowUp, Plus, Square, Paperclip, Globe, Image, Code, Search, Check } from 'lucide-react';
import { icon } from '@shared/Dialog';
import type { Attachment, Capabilities, Tool } from '@shared/api';
import { composerStore, setComposerText } from './composer/composerStore';
import { Dictation } from './Dictation';
import { Attachments } from './Attachments';
import { pastedFile, textLimit, originals } from './composer/paste';
const options = [
  ['web', 'Buscar na web', Globe],
  ['image', 'Criar imagem', Image],
  ['code', 'Executar no Code Interpreter', Code],
  ['file_search', 'Pesquisar arquivos', Search],
] as const;
interface Props {
  modeControl: ModeControl;
  reuse: Attachment[];
  unselect: (id: string) => void;
  caps?: Capabilities;
  busy: boolean;
  cancel: () => void;
  submit: (files: File[], tools: Tool[]) => Promise<boolean>;
}
export function Composer({ reuse, unselect, caps, busy, cancel, submit, modeControl }: Props) {
  const { text, selectedMode } = useSyncExternalStore(composerStore.subscribe, composerStore.get);
  const [tools, setTools] = useState<Tool[]>([]);
  const [menu, setMenu] = useState(false);
  const [files, setFiles] = useState<File[]>([]);
  const [error, setError] = useState('');
  const input = useRef<HTMLInputElement>(null);
  const editor = useRef<HTMLTextAreaElement>(null);
  function add(batch: File[]) {
    if (busy) return false;
    setMenu(false);
    if (batch.some((f) => f.name.startsWith('.') || f.name.toLowerCase().endsWith('.env'))) {
      setError('Arquivos ocultos e de ambiente não podem ser anexados.');
      return false;
    }
    const all = [...files, ...batch];
    if (
      all.length + reuse.length > 10 ||
      all.reduce((a, f) => a + f.size, 0) > (caps?.max_mb ?? 64) * 1024 ** 2
    ) {
      setError('Limite de anexos excedido.');
      return false;
    }
    setError('');
    setFiles(all);
    return true;
  }
  function send() {
    if (busy || (!text.trim() && !files.length && !reuse.length)) return;
    if (text.length > textLimit) {
      setError(
        'O texto supera o limite de 24.000 caracteres. Reduza ou anexe o trecho antes de enviar.',
      );
      return;
    }
    setMenu(false);
    void submit(files, tools).then((ok) => {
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
      onKeyDown={(e) => {
        if (e.key === 'Escape') setMenu(false);
      }}
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) setMenu(false);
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
          onClick={() => unselect(f.id)}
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
        remove={(f) => setFiles(files.filter((x) => x !== f))}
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
          if (busy) return;
          const incoming = Array.from(e.clipboardData.files);
          if (incoming.length && add(incoming)) {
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
          const merged = text.slice(0, area.selectionStart) + raw + text.slice(area.selectionStart);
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
        <button
          type="button"
          aria-label="Mais opções"
          aria-expanded={menu}
          className={icon + ' bg-soft'}
          disabled={busy}
          onClick={() => setMenu(!menu)}
        >
          <Plus size={20} />
        </button>
        {menu && (
          <div className="absolute bottom-14 left-1 z-10 grid max-h-[50dvh] max-w-[95%] overflow-auto rounded-2xl border border-line bg-panel p-2 text-sm shadow-xl">
            <button
              className="flex items-center gap-3 rounded-xl p-3 hover:bg-soft"
              type="button"
              onClick={() => input.current?.click()}
            >
              <Paperclip size={17} />
              Anexar arquivos
            </button>
            {options.map(([key, label, Icon]) => (
              <button
                type="button"
                key={key}
                className="flex items-center gap-3 rounded-xl p-3 hover:bg-soft disabled:opacity-45"
                aria-pressed={tools.includes(key)}
                disabled={!caps?.[key]}
                onClick={() => {
                  setTools(tools.includes(key) ? tools.filter((x) => x !== key) : [...tools, key]);
                  setMenu(false);
                }}
              >
                <Icon size={17} />
                {label}
                {tools.includes(key) && <Check size={14} />}
              </button>
            ))}
          </div>
        )}
        <select
          aria-label="Modo de resposta"
          title={caps?.models[selectedMode]}
          className="h-10 max-w-36 rounded-full bg-soft px-3 text-sm font-medium"
          disabled={busy || modeControl.busy}
          value={selectedMode}
          onChange={(e) => {
            const mode = modes.find(([v]) => v === e.target.value);
            if (mode) {
              void modeControl.save(mode[0]);
            }
          }}
        >
          {modes.map(([k, label]) => (
            <option key={k} value={k}>
              {label}
            </option>
          ))}
        </select>
        {options
          .filter(([key]) => tools.includes(key))
          .map(([key, label, Icon]) => (
            <button
              key={key}
              className={icon + ' bg-soft'}
              type="button"
              disabled={busy}
              aria-label={'Desativar ' + label}
              onClick={() => setTools(tools.filter((x) => x !== key))}
            >
              <Icon size={16} />
            </button>
          ))}
        <span className="flex-1" />
        <Dictation
          offline={!caps || caps.provider === 'mock'}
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
            disabled={!text.trim() && !files.length && !reuse.length}
            className="grid size-10 place-items-center rounded-full bg-accent text-inverse disabled:opacity-40"
          >
            <ArrowUp size={21} />
          </button>
        )}
      </div>
    </form>
  );
}
