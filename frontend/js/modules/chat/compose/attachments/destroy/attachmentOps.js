/**
 * @file frontend\js\modules\chat\compose\attachments\destroy\attachmentOps.js
 *
 * OperaÃ§Ãµes de remoÃ§Ã£o/limpeza do composer (remove/clear).
 * - Integra store + caches de preview + AttachmentDestroyer.
 * - ApÃ³s remover, atualiza o store, sincroniza input.files e solicita re-render do preview.
 *
 * Importante:
 * - A polÃ­tica de â€œo que acontece com upload remotoâ€ ao remover Ã© do AttachmentDestroyer.
 * - Este mÃ³dulo sÃ³ coordena a remoÃ§Ã£o do item do composer e sua UI.
 */
import { AttachmentDestroyer } from './AttachmentDestroyer.js';

import { __imgCache, __docCache, __clipCache } from '../preview/previewCaches.js';
import { requestPreviewUpdate } from '../preview/previewScheduler.js';
import { syncFileInput } from '../input/fileInputBinding.js';
import { syncSubmitButtonBlockedState } from '../ui/submitButtonState.js';

import {
  ensureFileUID,
  getCurrentFiles,
  getCurrentCodeClips,
  findFileByUid,
  getFileByIndex,
  removeFileByUid,
  findClipById,
  removeClipById,
} from '../store/filesStore.js';

function classifyPreviewKind(file) {
  const t = String(file?.type || '').toLowerCase();
  return (t && t.startsWith('image/')) ? 'image' : 'attachment';
}

function resolvePreviewFromCaches(uid, kind) {
  try {
    if (!uid) return { previewNode: null, cacheEntry: null, cacheMap: null };

    if (kind === 'image') {
      const cell = __imgCache.get(uid) || null;
      return { previewNode: cell?.root || null, cacheEntry: cell, cacheMap: __imgCache };
    }

    const node = __docCache.get(uid) || null;
    return { previewNode: node, cacheEntry: null, cacheMap: __docCache };
  } catch {
    return { previewNode: null, cacheEntry: null, cacheMap: null };
  }
}

function refreshComposerAttachments({ preview = true } = {}) {
  syncFileInput(getCurrentFiles());
  if (preview) {
    requestPreviewUpdate();
  }
  syncSubmitButtonBlockedState();
}

export const removeCurrentFile = async (indexOrUID, previewNode = null, options = {}) => {
  try {
    const refresh = options?.refresh !== false;
    let fileToRemove = null;

    if (typeof indexOrUID === 'string') {
      fileToRemove = findFileByUid(indexOrUID);
    } else if (Number.isInteger(indexOrUID)) {
      fileToRemove = getFileByIndex(indexOrUID);
    }

    if (!fileToRemove) return;

    ensureFileUID(fileToRemove);

    const uid = String(fileToRemove?.__uid || '').trim();
    if (!uid) return;

    const previewKind = classifyPreviewKind(fileToRemove);
    const cleanupType = (previewKind === 'image') ? 'image' : 'file';

    let cacheEntry = null;
    let cacheMap = (previewKind === 'image') ? __imgCache : __docCache;

    if (!previewNode) {
      const resolved = resolvePreviewFromCaches(uid, previewKind);
      previewNode = resolved.previewNode;
      cacheEntry = resolved.cacheEntry;
      cacheMap = resolved.cacheMap;
    } else if (previewKind === 'image') {
      cacheEntry = __imgCache.get(uid) || null;
      cacheMap = __imgCache;
    } else {
      cacheMap = __docCache;
    }

    const success = await AttachmentDestroyer.destroy({
      uidOrId: uid,
      type: cleanupType,
      previewNode,
      cacheEntry,
      cacheMap,
      isFile: true,
      file: fileToRemove,
      cleanupCaches: true,
    });

    if (success) {
      const removed = removeFileByUid(uid);

      if (!removed) {
        console.warn('[attachmentOps] Falha ao remover arquivo do store apÃ³s destroy:', uid);
      }

      if (refresh) {
        refreshComposerAttachments();
      }
    }
  } catch (error) {
    if (error?.name !== 'AbortError') console.error('Erro ao remover arquivo:', error);
  }
};

export const clearFiles = async (options = {}) => {
  const refresh = options?.refresh !== false;
  for (const file of [...getCurrentFiles()]) {
    ensureFileUID(file);
    const uid = String(file?.__uid || '').trim();
    if (!uid) continue;
    await removeCurrentFile(uid, null, { refresh: false });
  }
  if (refresh) {
    refreshComposerAttachments();
  }
};

export const removeCodeClip = async (id, previewNode = null, options = {}) => {
  try {
    const refresh = options?.refresh !== false;
    const clipId = String(id || '').trim();
    if (!clipId) return;

    const clipToRemove = findClipById(clipId);
    if (!clipToRemove) return;

    if (!previewNode) previewNode = __clipCache.get(clipId) || null;

    const success = await AttachmentDestroyer.destroy({
      uidOrId: clipToRemove.id,
      type: 'clip',
      previewNode,
      cacheMap: __clipCache,
      isFile: false,
      clipId: clipToRemove.id,
      cleanupCaches: true,
    });

    if (success) {
      removeClipById(clipId);
      if (refresh) {
        requestPreviewUpdate();
        syncSubmitButtonBlockedState();
      }
    }
  } catch (error) {
    if (error?.name !== 'AbortError') console.error('Erro ao remover clip:', error);
  }
};

export const clearCodeClips = async (options = {}) => {
  const refresh = options?.refresh !== false;
  for (const clip of [...getCurrentCodeClips()]) {
    await removeCodeClip(clip.id, null, { refresh: false });
  }
  if (refresh) {
    requestPreviewUpdate();
    syncSubmitButtonBlockedState();
  }
};

export const clearAllAttachments = async (options = {}) => {
  const refresh = options?.refresh !== false;
  await clearFiles({ refresh: false });
  await clearCodeClips({ refresh: false });
  refreshComposerAttachments({ preview: refresh });
};

async function releaseCurrentFileLocally(uid, previewNode = null, options = {}) {
  const refresh = options?.refresh !== false;
  const fileToRelease = findFileByUid(uid);
  if (!fileToRelease) return;

  ensureFileUID(fileToRelease);

  const normalizedUid = String(fileToRelease?.__uid || '').trim();
  if (!normalizedUid) return;

  const previewKind = classifyPreviewKind(fileToRelease);
  const cleanupType = previewKind === 'image' ? 'image' : 'file';

  let cacheEntry = null;
  let cacheMap = previewKind === 'image' ? __imgCache : __docCache;

  if (!previewNode) {
    const resolved = resolvePreviewFromCaches(normalizedUid, previewKind);
    previewNode = resolved.previewNode;
    cacheEntry = resolved.cacheEntry;
    cacheMap = resolved.cacheMap;
  } else if (previewKind === 'image') {
    cacheEntry = __imgCache.get(normalizedUid) || null;
    cacheMap = __imgCache;
  } else {
    cacheMap = __docCache;
  }

  const success = await AttachmentDestroyer.destroy({
    uidOrId: normalizedUid,
    type: cleanupType,
    previewNode,
    cacheEntry,
    cacheMap,
    isFile: true,
    file: fileToRelease,
    cleanupCaches: true,
    uploadDisposition: 'detach',
  });

  if (!success) return;

  removeFileByUid(normalizedUid);
  if (refresh) {
    refreshComposerAttachments();
  }
}

async function releaseCodeClipLocally(clipId, previewNode = null, options = {}) {
  const refresh = options?.refresh !== false;
  const normalizedClipId = String(clipId || '').trim();
  if (!normalizedClipId) return;

  const clipToRelease = findClipById(normalizedClipId);
  if (!clipToRelease) return;

  if (!previewNode) previewNode = __clipCache.get(normalizedClipId) || null;

  const success = await AttachmentDestroyer.destroy({
    uidOrId: normalizedClipId,
    type: 'clip',
    previewNode,
    cacheMap: __clipCache,
    isFile: false,
    clipId: normalizedClipId,
    cleanupCaches: true,
    uploadDisposition: 'detach',
  });

  if (!success) return;

  removeClipById(normalizedClipId);
  if (refresh) {
    requestPreviewUpdate();
    syncSubmitButtonBlockedState();
  }
}

export const releaseSubmittedAttachments = async (options = {}) => {
  const refresh = options?.refresh !== false;

  for (const file of [...getCurrentFiles()]) {
    ensureFileUID(file);
    const uid = String(file?.__uid || '').trim();
    if (!uid) continue;
    await releaseCurrentFileLocally(uid, null, { refresh: false });
  }

  for (const clip of [...getCurrentCodeClips()]) {
    const clipId = String(clip?.id || '').trim();
    if (!clipId) continue;
    await releaseCodeClipLocally(clipId, null, { refresh: false });
  }

  refreshComposerAttachments({ preview: refresh });
};

