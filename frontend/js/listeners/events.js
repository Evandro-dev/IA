// Registra listeners base da aplicação (submit, paste, enter, file input, cancelar)
import { handleFormSubmit } from '../modules/chat/compose/actions/message/form/handleFormSubmit.js';
import { handlePaste } from '../modules/chat/compose/attachments/handlers/paste/handlePaste.js';
import { handleKeyDown } from '../modules/chat/compose/actions/message/keyboard/handleKeyDown.js';
import { handleFileInputChange } from '../modules/chat/compose/attachments/handlers/fileinput/handleFileInputChange.js';
import { cancelProcessing } from '../modules/chat/compose/actions/message/cancel/cancelProcessing.js';

export const setupBaseEventListeners = (context) => {
  const { chatForm, textarea, fileInput, submitButton } = context.dom;

  // Submit do formulário → delega para a ação de envio
  chatForm.addEventListener('submit', handleFormSubmit);

  // Colagem de imagens no compose (Ctrl+V)
  textarea.addEventListener('paste', handlePaste);

  // Envio via Enter (sem Shift)
  textarea.addEventListener('keydown', handleKeyDown);

  // Input manual de arquivos
  fileInput.addEventListener('change', handleFileInputChange);

  // Cancelamento via botão (quando em processamento)
  submitButton.addEventListener('click', (e) => {
    if (submitButton.classList.contains('processing')) {
      e.preventDefault();
      cancelProcessing();
    }
  });
};
