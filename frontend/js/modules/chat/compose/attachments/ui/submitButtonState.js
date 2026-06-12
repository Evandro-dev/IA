import { isAIEnabled } from '../../../../../tests/aiToggle.js';
import { getCurrentCodeClips, getCurrentFiles } from '../store/filesStore.js';
import { getUploadForFile } from '../upload/uploadFacade.js';

function getAttachmentUploadKeys() {
  const fileKeys = getCurrentFiles()
    .map((file) => String(file?.__uid || '').trim())
    .filter(Boolean);

  const clipKeys = getCurrentCodeClips()
    .map((clip) => String(clip?.id || '').trim())
    .filter(Boolean);

  return [...fileKeys, ...clipKeys];
}

export function isSubmitBlockedByPendingUploads() {
  if (!isAIEnabled()) return false;

  const keys = getAttachmentUploadKeys();
  if (!keys.length) return false;

  return keys.some((key) => {
    const upload = getUploadForFile(key);
    if (!upload || typeof upload.getState !== 'function') return true;

    const state = upload.getState() || {};
    const uploadState = String(state.state || '').trim().toLowerCase();
    const fileId = String(state.fileId || '').trim();

    return uploadState !== 'completed' || !fileId;
  });
}

export function syncSubmitButtonBlockedState(submitButton = window.__chatDomRefs?.submitButton) {
  if (!(submitButton instanceof HTMLElement)) return false;

  if (window.__chatIsProcessing || submitButton.classList.contains('processing')) {
    submitButton.classList.remove('uploads-pending');
    submitButton.disabled = false;
    submitButton.removeAttribute('aria-disabled');
    return false;
  }

  const blocked = isSubmitBlockedByPendingUploads();
  submitButton.classList.toggle('uploads-pending', blocked);
  submitButton.disabled = blocked;

  if (blocked) {
    submitButton.setAttribute('aria-disabled', 'true');
    submitButton.title = 'Aguarde os anexos terminarem de enviar';
  } else {
    submitButton.removeAttribute('aria-disabled');
    submitButton.title = 'Enviar';
  }

  return blocked;
}
