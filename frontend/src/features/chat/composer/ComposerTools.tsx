import { useRef, useState } from 'react';
import { Plus, Paperclip, Globe, Image, Code, Search, Check } from 'lucide-react';
import { icon } from '@shared/Dialog';
import type { Capabilities, Tool } from '@shared/api';
import { modes, type ModeControl } from '../../settings/useResponseMode';
import type { ComposerState } from './composerTypes';

const options = [
  ['web', 'Buscar na web', Globe],
  ['image', 'Criar imagem', Image],
  ['code', 'Executar no Code Interpreter', Code],
  ['file_search', 'Pesquisar arquivos', Search],
] as const;

interface Props {
  modeControl: ModeControl;
  selectedMode: ComposerState['selectedMode'];
  tools: Tool[];
  setTools: (next: Tool[]) => void;
  caps?: Capabilities;
  busy: boolean;
  attach: () => void;
}
export function ComposerTools({
  modeControl,
  selectedMode,
  tools,
  setTools,
  caps,
  busy,
  attach,
}: Props) {
  const [menu, setMenu] = useState(false);
  const toggle = useRef<HTMLButtonElement>(null);
  function close() {
    setMenu(false);
    toggle.current?.focus();
  }
  return (
    <>
      <div
        className="flex"
        onBlur={(e) => {
          if (!e.currentTarget.contains(e.relatedTarget)) setMenu(false);
        }}
        onKeyDown={(e) => {
          if (menu && e.key === 'Escape') {
            e.preventDefault();
            e.stopPropagation();
            close();
          }
        }}
      >
        <button
          type="button"
          ref={toggle}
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
              onClick={() => {
                close();
                attach();
              }}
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
                disabled={!caps?.enabled || !caps[key]}
                onClick={() => {
                  setTools(tools.includes(key) ? tools.filter((x) => x !== key) : [...tools, key]);
                  close();
                }}
              >
                <Icon size={17} />
                {label}
                {tools.includes(key) && <Check size={14} />}
              </button>
            ))}
          </div>
        )}
      </div>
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
    </>
  );
}
