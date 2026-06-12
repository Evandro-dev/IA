import { isAIEnabled } from '../../../../../tests/aiToggle.js';
import { createUploadForFile, getUploadForFile } from './uploadFacade.js';
import { createClipFile } from '../shared/clipFile.js';

export function ensureUploadPrepared(fileUID, file, options = {}) {
  const uid = String(fileUID || '').trim();
  if (!uid || !isAIEnabled()) return null;

  const existing = getUploadForFile(uid);
  if (existing) return existing;

  if (!file) return null;
  return createUploadForFile(file, uid, options);
}

export function ensureUploadsPrepared({ files = [], codeClips = [] } = {}) {
  if (!isAIEnabled()) return;

  for (const file of Array.isArray(files) ? files : []) {
    const uid = String(file?.__uid || '').trim();
    if (!uid) continue;
    ensureUploadPrepared(uid, file);
  }

  for (const clip of Array.isArray(codeClips) ? codeClips : []) {
    const clipId = String(clip?.id || '').trim();
    if (!clipId) continue;
    ensureUploadPrepared(clipId, createClipFile(clip), { isClip: true });
  }
}
