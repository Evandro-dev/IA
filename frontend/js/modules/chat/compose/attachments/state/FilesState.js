/**
 * frontend/js/modules/chat/compose/attachments/state/FilesState_Novo.js
 * FilesState (façade/orquestração leve)
 * - Exposição única da API pública de anexos para o resto do app.
 * - Coordena store + preview + upload sem carregar regra de negócio pesada.
 * - clearComposerQueue() => limpa estado do composer; não destrói/cancela upload
 *
 * IDs:
 * - file.__uid  => attachmentId local (UI/cache/upload tracking)
 * - upload.fileId => file_id da OpenAI (só existe após upload completed)
 */
import {
  getCurrentFiles,
  getCurrentCodeClips,
  getTotalAttachmentsCount,
  setFiles,
  addFile,
  addCodeClipToStore,
  hasPendingAttachments,
  collectAttachments,
  clearQueueState,
} from '../store/filesStore.js';

import {
  initFiles as _initFiles,
  syncFileInput as _syncFileInput,
} from '../input/fileInputBinding.js';

import {
  requestPreviewUpdate,
} from '../preview/previewScheduler.js';
import { syncSubmitButtonBlockedState } from '../ui/submitButtonState.js';

import {
  updateFilePreview,
} from '../preview/previewRenderer.js';

import {
  removeCurrentFile,
  clearFiles,
  removeCodeClip,
  clearCodeClips,
  clearAllAttachments,
  releaseSubmittedAttachments,
} from '../destroy/attachmentOps.js';

import {
  createUploadForFile,
  getUploadForFile,
} from '../upload/uploadFacade.js';

import { ensureUploadsPrepared } from '../upload/uploadPreparation.js';
import { ensureUploadsStarted } from '../upload/uploadOrchestrator.js';

// (exporte de caches)
import {
  __imgCache,
  __docCache,
  __clipCache,
} from '../preview/previewCaches.js';

export {
  // caches (paridade com original)
  __imgCache,
  __docCache,
  __clipCache,

  // store API
  getCurrentFiles,
  getCurrentCodeClips,
  getTotalAttachmentsCount,
  hasPendingAttachments,
  collectAttachments,

  // preview API
  updateFilePreview,

  // destroy API
  removeCurrentFile,
  clearFiles,
  removeCodeClip,
  clearCodeClips,
  clearAllAttachments,
  releaseSubmittedAttachments,

  // upload API
  createUploadForFile,
  getUploadForFile,
};

export const initFiles = (fileInput) => _initFiles(fileInput);

// mantém assinatura antiga (sem args)
export const syncFileInput = () => {
  _syncFileInput(getCurrentFiles());
};

function getPreviewHost() {
  return window.__chatDomRefs?.filePreview || null;
}

function prepareUploadsForCurrentAttachments() {
  ensureUploadsPrepared({
    files: getCurrentFiles(),
    codeClips: getCurrentCodeClips(),
  });
}

// helper: inicia uploads depois do render do preview (microtask após requestPreviewUpdate)
function scheduleUploadsStartAfterPreview() {
  queueMicrotask(() => {
    ensureUploadsStarted({
      files: getCurrentFiles(),
      codeClips: getCurrentCodeClips(),
    });
  });
}

// mantém comportamento antigo: seta estado + sync + rerender
export const setCurrentFiles = (files) => {
  setFiles(files);
  prepareUploadsForCurrentAttachments();
  _syncFileInput(getCurrentFiles());
  requestPreviewUpdate(getPreviewHost());
  syncSubmitButtonBlockedState();
  scheduleUploadsStartAfterPreview();
};

export const addCurrentFile = (file) => {
  addFile(file);
  prepareUploadsForCurrentAttachments();
  _syncFileInput(getCurrentFiles());
  requestPreviewUpdate(getPreviewHost());
  syncSubmitButtonBlockedState();
  scheduleUploadsStartAfterPreview();
};

// mantém comportamento antigo: adiciona clip + rerender
export const addCodeClip = (clip) => {
  addCodeClipToStore(clip);
  prepareUploadsForCurrentAttachments();
  requestPreviewUpdate(getPreviewHost());
  syncSubmitButtonBlockedState();
  scheduleUploadsStartAfterPreview();
};

// limpa fila do composer (estado) sem destruir uploads/caches
export const clearComposerQueue = (filePreviewEl = null) => {
  clearQueueState();
  _syncFileInput(getCurrentFiles());
  requestPreviewUpdate(filePreviewEl || getPreviewHost());
  syncSubmitButtonBlockedState();
};
