import { syncSubmitButtonBlockedState } from '../../../attachments/ui/submitButtonState.js';

export function clearComposerText(textarea) {
  if (!textarea) return;

  textarea.value = '';
  textarea.style.height = '';
  textarea.dispatchEvent(new Event('input', { bubbles: true }));
}

export function updateUIState(isProcessing, submitButton) {
  if (!submitButton) return;

  const sendIcon = submitButton.querySelector('svg:nth-of-type(1)');
  const stopIcon = submitButton.querySelector('svg:nth-of-type(2)');
  submitButton.classList.toggle('processing', !!isProcessing);

  if (isProcessing) {
    submitButton.classList.remove('uploads-pending');
    submitButton.disabled = false;
    submitButton.removeAttribute('aria-disabled');
    submitButton.title = 'Cancelar';
    if (sendIcon) sendIcon.style.display = 'none';
    if (stopIcon) stopIcon.style.display = 'inline';
    return;
  }

  if (sendIcon) sendIcon.style.display = 'inline';
  if (stopIcon) stopIcon.style.display = 'none';
  syncSubmitButtonBlockedState(submitButton);
}

export function extractErrorCode(errorMessage) {
  const match = String(errorMessage || '').match(/\b\d{3}:\s*(\w+)\b/);
  return match ? match[1] : null;
}
