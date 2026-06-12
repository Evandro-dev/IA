import { getErrorInfo } from '../../../../../../utils/feedback/errorMapper.js';
import { showToast } from '/js/utils/feedback/toast.js';
import { isSubmitBlockedByPendingUploads, syncSubmitButtonBlockedState } from '../../../attachments/ui/submitButtonState.js';

export function handleKeyDown(e) {
  const dom = window.__chatDomRefs;

  if (e.key === 'Enter' && !e.shiftKey) {
    if (window.__chatIsProcessing) {
      e.preventDefault();
      const { message, type, debug } = getErrorInfo('answer_in_progress', 400);
      showToast({ message: `${debug} - ${message}`, type, duration: 3000 });
      return;
    }

    syncSubmitButtonBlockedState(dom?.submitButton);
    if (isSubmitBlockedByPendingUploads()) {
      e.preventDefault();
      showToast({
        message: 'Aguarde os anexos terminarem de enviar antes de enviar a mensagem.',
        type: 'info',
        duration: 3000,
      });
      return;
    }

    e.preventDefault();
    dom.chatForm.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
  }
}
