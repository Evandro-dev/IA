// weba\main.js
import { getElements, initUI } from './js/core/dom.js';
import { setupBaseEventListeners } from './js/listeners/events.js';
import { initFiles } from './js/modules/chat/compose/attachments/state/FilesState.js';
import { setupSpeechToText } from './js/modules/chat/compose/speech/speech-to-text/core/index.js';
import { handleGlobalModalEvents } from './js/handlers/handleModals.js';
import { setupModeToggle } from './js/modules/chat/components/ModeToggle/setupModeToggle.js';

// boot do ImageViewer (delegação global no document + singleton no body)
import { getImageViewerHost } from './js/modules/chat/components/ImageViewer/ImageViewerHost.js';

// Inicializa refs globais para outros módulos (mantido)
const dom = getElements();
window.__chatDomRefs = dom;

document.addEventListener('DOMContentLoaded', () => {
  // garante que o viewer existe e que a delegação [data-open-image-viewer] está ativa
  try { getImageViewerHost(); } catch {}

  // Bind inicial do input de arquivos (reflete o estado no <input>)
  initFiles(dom.fileInput);

  // Foco inicial
  initUI(dom.textarea);

  // Listeners base do app (submit, paste, enter, file input, cancelar)
  setupBaseEventListeners({ dom });

  // Ditado (speech-to-text)
  setupSpeechToText(dom);

  // Modais globais
  handleGlobalModalEvents();

  // configura o toggle de modo fora do main.js
  setupModeToggle();
});
