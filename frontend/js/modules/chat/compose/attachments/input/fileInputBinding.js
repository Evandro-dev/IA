// frontend/js/modules/chat/compose/attachments/input/fileInputBinding.js

import { handleFileInputChange } from '../handlers/fileinput/handleFileInputChange.js';

let boundFileInput = null;
let boundChangeHandler = null;

/**
 * Registra o input de arquivos do composer.
 * - evita listener duplicado no mesmo handler
 * - expÃµe a ref em window.__chatDomRefs.fileInput
 */
export function initFiles(fileInput) {
  if (!(fileInput instanceof HTMLInputElement)) return null;

  if (boundFileInput && boundChangeHandler && boundFileInput !== fileInput) {
    boundFileInput.removeEventListener('change', boundChangeHandler);
  }

  boundFileInput = fileInput;

  if (!boundChangeHandler) {
    boundChangeHandler = (e) => handleFileInputChange(e);
  }

  boundFileInput.removeEventListener('change', boundChangeHandler);
  boundFileInput.addEventListener('change', boundChangeHandler);

  window.__chatDomRefs = window.__chatDomRefs || {};
  window.__chatDomRefs.fileInput = boundFileInput;

  return boundFileInput;
}

/**
 * Tenta refletir o estado atual do store no input.
 * Usa DataTransfer quando disponÃ­vel.
 * MantÃ©m uma cÃ³pia shadow por compatibilidade/debug.
 */
export function syncFileInput(files = []) {
  if (!boundFileInput) return;

  const safeFiles = Array.isArray(files)
    ? files.filter((f) => typeof File === 'undefined' || f instanceof File)
    : [];

  try {
    boundFileInput.__filesShadow = safeFiles.slice();
  } catch {}

  if (!safeFiles.length) {
    try {
      boundFileInput.value = '';
    } catch {}
    return;
  }

  if (typeof DataTransfer === 'undefined') return;

  try {
    const dt = new DataTransfer();
    for (const file of safeFiles) {
      dt.items.add(file);
    }
    boundFileInput.files = dt.files;
  } catch (err) {
    console.warn('fileInputBinding.syncFileInput: falha ao sincronizar input.files', err);
  }
}
