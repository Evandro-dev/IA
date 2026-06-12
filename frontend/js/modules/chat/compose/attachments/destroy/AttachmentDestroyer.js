import {
  cleanupFileMetadata,
  cleanupInternalCaches,
  cleanupMemoryResources,
  removePreviewNode,
} from './attachmentDestroyMemory.js';
import {
  cleanupOnPageUnload,
  cleanupUpload,
  removeFromUploadManager,
} from './attachmentDestroyUpload.js';
import {
  closeSidePanelItem,
  resolveSidePanelItem,
} from './attachmentDestroySidePanel.js';
import { telemetry } from '../../../telemetry/telemetry.js';

export class AttachmentDestroyer {
  static #globalCleanupBound = false;

  static async destroy({
    uidOrId,
    type = 'file',
    previewNode = null,
    cacheEntry = null,
    cacheMap = null,
    isFile = true,
    file = null,
    cleanupCaches = true,
    uploadDisposition = 'cleanup',
  } = {}) {
    if (!uidOrId) {
      console.warn('AttachmentDestroyer: uidOrId e obrigatorio');
      return false;
    }

    const uploadKey = String(uidOrId);

    try {
      telemetry.emit?.('attachment.destroy.start', {
        uidOrId,
        type,
        isFile,
        uploadDisposition,
        hasPreviewNode: !!previewNode,
        hasCacheEntry: !!cacheEntry,
        hasCacheMap: !!cacheMap,
      });

      removePreviewNode(previewNode);

      const item = resolveSidePanelItem({ uidOrId, type, isFile });
      await closeSidePanelItem(item);

      cleanupMemoryResources(previewNode, cacheEntry, type, file);

      if (cleanupCaches) {
        cleanupInternalCaches(uidOrId, cacheMap, type);
      }

      if (file) {
        cleanupFileMetadata(file);
      }

      try {
        if (uploadDisposition === 'cleanup') {
          await cleanupUpload(uploadKey);
        } else {
          telemetry.emit?.('attachment.destroy.upload.detached', {
            uidOrId,
            type,
            uploadKey,
          });
        }
      } catch (error) {
        console.error('AttachmentDestroyer: Erro ao limpar upload:', error);
        telemetry.emit?.('attachment.destroy.upload.error', {
          uidOrId,
          type,
          error: String(error),
        });
      } finally {
        try { removeFromUploadManager(uploadKey); } catch {}
      }

      telemetry.emit?.('attachment.destroy.success', {
        uidOrId,
        type,
        uploadKey,
        sidePanelKind: item?.kind || null,
        sidePanelId: item?.id || null,
      });

      return true;
    } catch (error) {
      telemetry.emit?.('attachment.destroy.error', {
        uidOrId,
        type,
        error: String(error),
        stack: error?.stack,
      });

      console.error('AttachmentDestroyer - Erro ao destruir anexo:', error);
      return false;
    }
  }

  static async destroyAll(destructionList) {
    if (!Array.isArray(destructionList) || destructionList.length === 0) return [];

    telemetry.emit?.('attachment.destroyAll.start', { count: destructionList.length });

    const results = await Promise.allSettled(
      destructionList.map(async (config) => {
        try {
          const success = await this.destroy(config);
          return { success, uidOrId: config.uidOrId };
        } catch (error) {
          return { success: false, uidOrId: config.uidOrId, error: String(error) };
        }
      }),
    );

    const successful = results.filter((entry) => entry.status === 'fulfilled' && entry.value.success).length;
    const failed = results.length - successful;

    telemetry.emit?.('attachment.destroyAll.complete', {
      total: results.length,
      successful,
      failed,
    });

    return results.map((entry) => entry.status === 'fulfilled'
      ? entry.value
      : {
          success: false,
          uidOrId: 'unknown',
          error: entry.reason?.message || 'Unknown error',
        });
  }

  static cleanupOnPageUnload() {
    cleanupOnPageUnload();
  }

  static setupGlobalCleanup() {
    if (this.#globalCleanupBound) return;
    this.#globalCleanupBound = true;
    window.addEventListener('beforeunload', () => this.cleanupOnPageUnload());
    telemetry.emit?.('attachment.destroy.globalCleanup.setup', {});
  }
}

export default AttachmentDestroyer;

export function destroyAttachment(...args) {
  return AttachmentDestroyer.destroy(...args);
}
