import { useSyncExternalStore } from 'react';
import { Group, Row, Switch } from './Rows';
import { modes, type ModeControl } from './useResponseMode';
import { composerStore, getComposerState } from '../chat/composer/composerStore';
import type { Appearance, Visual } from '../sidebar/preferences';
const current = () => getComposerState().selectedMode;
export function General({ visual, mode }: { visual: Appearance; mode: ModeControl }) {
  const selected = useSyncExternalStore(composerStore.subscribe, current);
  return (
    <>
      <Group title="Interface">
        <Row label="Aparência" description="Escolha o tema ou acompanhe o dispositivo.">
          <select
            aria-label="Aparência"
            className="settings-select"
            value={visual.value.theme}
            onChange={(e) => visual.patch({ theme: e.target.value as Visual['theme'] })}
          >
            <option value="system">Sistema</option>
            <option value="light">Claro</option>
            <option value="dark">Escuro</option>
          </select>
        </Row>
        <Row label="Barra lateral recolhida" description="Use apenas ícones em telas grandes.">
          <Switch
            label="Recolher a lateral no desktop"
            checked={visual.value.collapsed}
            toggle={() => visual.patch({ collapsed: !visual.value.collapsed })}
          />
        </Row>
        <Row
          label="Preferências visuais"
          description="Restaure o tema e as seções da barra neste navegador."
        >
          <button className="settings-select" onClick={visual.reset}>
            Restaurar padrões
          </button>
        </Row>
      </Group>
      <Group title="Conversas">
        <Row
          label="Modo de resposta padrão"
          description="Sincronizado com o seletor do chat e salvo na sua conta."
        >
          <select
            className="settings-select"
            aria-label="Modo de resposta padrão"
            disabled={mode.busy}
            value={selected}
            onChange={(e) => {
              const choice = modes.find(([value]) => value === e.target.value);
              if (choice) void mode.save(choice[0]);
            }}
          >
            {modes.map(([value, title]) => (
              <option key={value} value={value}>
                {title}
              </option>
            ))}
          </select>
        </Row>
        {mode.error && (
          <p role="alert" className="pt-2 text-danger">
            {mode.error}
          </p>
        )}
      </Group>
    </>
  );
}
