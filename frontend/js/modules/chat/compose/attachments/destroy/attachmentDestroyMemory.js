import { telemetry } from '../../../telemetry/telemetry.js';

export function removePreviewNode(previewNode) {
  try {
    if (previewNode && previewNode.parentNode) {
      previewNode.parentNode.removeChild(previewNode);
      telemetry.emit?.('attachment.destroy.dom.removed', { nodeType: previewNode.nodeName });
    }
  } catch {}
}

export function cleanupInternalCaches(uidOrId, cacheMap, type) {
  try {
    const key = String(uidOrId);
    if (cacheMap instanceof Map && cacheMap.has(key)) {
      cacheMap.delete(key);
      telemetry.emit?.('attachment.destroy.cache.cleared', {
        type,
        uidOrId: key,
        removedFrom: ['cacheMap'],
        totalRemoved: 1,
      });
    }
  } catch {}
}

export function cleanupFileMetadata(file) {
  try {
    if (file && typeof file === 'object') {
      const customProps = ['__reader', '__uploadInstance'];
      customProps.forEach((prop) => { try { delete file[prop]; } catch {} });

      telemetry.emit?.('attachment.destroy.fileMetadata.cleared', {
        propsRemoved: customProps.length,
      });
    }
  } catch {}
}

function revokeObjectURLs(previewNode, cacheEntry, type) {
  try {
    if (previewNode?.__objectUrl && String(previewNode.__objectUrl).startsWith('blob:')) {
      URL.revokeObjectURL(previewNode.__objectUrl);
      telemetry.emit?.('attachment.destroy.objectURL.revoked', { type, from: 'nodeProperty' });
    }

    if (type === 'image' && cacheEntry?.url && String(cacheEntry.url).startsWith('blob:')) {
      URL.revokeObjectURL(cacheEntry.url);
      telemetry.emit?.('attachment.destroy.objectURL.revoked', { type, from: 'cache' });
    }

    if (!previewNode) return;

    if (previewNode.tagName === 'IMG' && previewNode.src && String(previewNode.src).startsWith('blob:')) {
      URL.revokeObjectURL(previewNode.src);
      telemetry.emit?.('attachment.destroy.objectURL.revoked', { type, from: 'imgSrc' });
    }

    const blobElements = previewNode.querySelectorAll('[src^="blob:"], [href^="blob:"]');
    blobElements.forEach((el) => {
      const url = el.src || el.href;
      if (url) URL.revokeObjectURL(url);
    });

    if (blobElements.length > 0) {
      telemetry.emit?.('attachment.destroy.objectURL.revoked', {
        type,
        from: 'children',
        count: blobElements.length,
      });
    }
  } catch {}
}

export function cleanupMemoryResources(previewNode, cacheEntry, type, file) {
  try {
    revokeObjectURLs(previewNode, cacheEntry, type);

    if (previewNode?.__uploadCleanup && typeof previewNode.__uploadCleanup === 'function') {
      previewNode.__uploadCleanup();
      telemetry.emit?.('attachment.destroy.previewCleanup.executed', { type });
    }

    if (previewNode) {
      const progressRing = previewNode.querySelector('.upload-progress-ring');
      if (progressRing?.parentNode) progressRing.parentNode.removeChild(progressRing);
    }

    if (cacheEntry?.cleanup && typeof cacheEntry.cleanup === 'function') {
      cacheEntry.cleanup();
    }

    if (file && file.__reader) {
      try { file.__reader.abort?.(); file.__reader = null; } catch {}
    }
  } catch {}
}
