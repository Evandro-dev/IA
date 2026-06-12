// Handler fininho: captura o <form submit> e chama a ação de envio.
import { submitMessage } from '../submit/submitMessage.js';
import { showToast } from '/js/utils/feedback/toast.js';
import { isSubmitBlockedByPendingUploads, syncSubmitButtonBlockedState } from '../../../attachments/ui/submitButtonState.js';

export function handleFormSubmit(e) {
  e.preventDefault();
  syncSubmitButtonBlockedState();
  if (isSubmitBlockedByPendingUploads()) {
    showToast({
      message: 'Aguarde os anexos terminarem de enviar antes de enviar a mensagem.',
      type: 'info',
      duration: 3000,
    });
    return;
  }
  submitMessage();
}
