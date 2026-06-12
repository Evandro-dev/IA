import { globalUploadManager } from '../upload/UploadManager.js';
import { telemetry } from '../../../telemetry/telemetry.js';
import { closeAllSidePanelItems } from './attachmentDestroySidePanel.js';

export async function cleanupUpload(uploadKey) {
  try {
    const uploadInstance = globalUploadManager.getUpload(uploadKey);
    if (!uploadInstance) return;

    const state = uploadInstance.getState();
    telemetry.emit?.('attachment.destroy.upload.state', {
      uploadKey,
      state: state.state,
      progress: state.progress,
      fileId: state.fileId,
    });

    if (state.state === 'uploading' || state.state === 'creating' || state.state === 'completing') {
      try { await uploadInstance.cancelOrDelete(); }
      catch (error) { if (error?.name !== 'AbortError') console.warn('Erro ao cancelar upload durante destruicao:', error); }
      telemetry.emit?.('attachment.destroy.upload.cancelled', { uploadKey, uploadId: state.uploadId });
      return;
    }

    if (state.state === 'error') {
      try { await uploadInstance.cancelOrDelete(); }
      catch (error) { if (error?.name !== 'AbortError') console.warn('Erro ao cancelar upload em erro:', error); }
      telemetry.emit?.('attachment.destroy.upload.error.cancelled', { uploadKey, uploadId: state.uploadId });
      return;
    }

    if (state.state === 'completed' && state.fileId) {
      try { await uploadInstance.cancelOrDelete(); }
      catch (error) { if (error?.name !== 'AbortError') console.warn('Erro ao deletar arquivo completado:', error); }
      return;
    }

    if (state.state === 'cancelled' || state.state === 'pending') {
      telemetry.emit?.('attachment.destroy.upload.no_cleanup_needed', { uploadKey, state: state.state });
    }
  } catch (error) {
    if (error?.name !== 'AbortError') {
      telemetry.emit?.('attachment.destroy.upload.cleanup.error', {
        uploadKey,
        error: String(error),
        stack: error?.stack,
      });
    }
  }
}

export function removeFromUploadManager(uploadKey) {
  try {
    globalUploadManager.removeUpload(uploadKey);
    telemetry.emit?.('attachment.destroy.uploadManager.removed', { uploadKey });
  } catch {}
}

export function cleanupOnPageUnload() {
  try {
    const activeUploads = globalUploadManager.getActiveUploads();
    activeUploads.forEach((upload) => {
      if (upload.state === 'uploading' || upload.state === 'creating') {
        globalUploadManager.cancelUpload(upload.fileUID).catch(() => {});
      }
    });

    globalUploadManager.clearAll();
    closeAllSidePanelItems();

    telemetry.emit?.('attachment.destroy.pageUnload.cleanup', {
      activeUploads: activeUploads.length,
    });
  } catch (error) {
    console.error('AttachmentDestroyer: Erro no cleanup do unload:', error);
  }
}
