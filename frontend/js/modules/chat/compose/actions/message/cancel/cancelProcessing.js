import { syncSubmitButtonBlockedState } from '../../../attachments/ui/submitButtonState.js';

let abortController = null;

export function setAbortController(controller) {
  abortController = controller;
}

const safeUpdateUIState = (isProcessing, submitButton) => {
  if (!submitButton) return;
  const sendIcon = submitButton.querySelector('svg:nth-of-type(1)');
  const stopIcon = submitButton.querySelector('svg:nth-of-type(2)');

  submitButton.classList.toggle('processing', !!isProcessing);
  submitButton.title = isProcessing ? 'Cancelar' : 'Enviar';

  if (sendIcon) sendIcon.style.display = isProcessing ? 'none' : 'inline';
  if (stopIcon) stopIcon.style.display = isProcessing ? 'inline' : 'none';
};

export function cancelProcessing() {
  const dom = window.__chatDomRefs || {};
  if (abortController && !abortController.signal.aborted) {
    try { abortController.abort(); } catch {}
  }
  abortController = null;
  window.__chatIsProcessing = false;
  safeUpdateUIState(false, dom.submitButton);
  syncSubmitButtonBlockedState(dom.submitButton);
}
