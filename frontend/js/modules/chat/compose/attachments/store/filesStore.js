/**
 * @file frontend\js\modules\chat\compose\attachments\store\filesStore.js
 *
 * Store â€œpuroâ€ do composer para anexos.
 * - Armazena currentFiles (File[]) e currentCodeClips (objetos de clip).
 * - NÃƒO faz render, NÃƒO mexe em DOM, NÃƒO cria ObjectURL, NÃƒO chama upload/destroy.
 *
 * IDs (contrato):
 * - file.__uid: attachmentId local (obrigatÃ³rio para preview/upload tracking)
 * - file.__seq: ordem estÃ¡vel de render/entrada
 * - clip.id: clipId local
 * - clip.__seq: ordem estÃ¡vel (mesmo contador de seq)
 */
import { detectLanguage } from '../../../lib/lang/detector.js';
import { resolveFormat } from '../../../ui/utils/attachments/attachmentFormat.js';

let currentFiles = [];
let currentCodeClips = [];
let __seqCounter = 0;

export const getCurrentFiles = () => [...currentFiles];
export const getCurrentCodeClips = () => [...currentCodeClips];
export const getTotalAttachmentsCount = () => currentFiles.length + currentCodeClips.length;

export function ensureFileUID(file) {
  try {
    if (file && typeof file === 'object') {
      if (!String(file.__uid || '').trim()) {
        Object.defineProperty(file, '__uid', {
          value: `att_${Math.random().toString(36).slice(2, 8)}${Date.now().toString(36).slice(-3)}`,
          enumerable: false, configurable: true, writable: false,
        });
      }

      if (file.__seq == null) {
        Object.defineProperty(file, '__seq', {
          value: ++__seqCounter,
          enumerable: false, configurable: true, writable: false,
        });
      }
    }
  } catch {}
  return file;
}

// setters/mutators (sem DOM)
export const setFiles = (files) => {
  currentFiles = Array.isArray(files) ? files.map(ensureFileUID) : [];
};

export const addFile = (file) => {
  if (!file) return;
  currentFiles.push(ensureFileUID(file));
};

export const findFileByUid = (uid) => {
  const id = String(uid || '').trim();
  if (!id) return null;
  return currentFiles.find(f => String(f?.__uid || '').trim() === id) || null;
};

export const getFileByIndex = (idx) => {
  if (!Number.isInteger(idx) || idx < 0 || idx >= currentFiles.length) return null;
  return currentFiles[idx] || null;
};

export const removeFileByUid = (uid) => {
  const id = String(uid || '').trim();
  if (!id) return false;
  const before = currentFiles.length;
  currentFiles = currentFiles.filter(f => String(f?.__uid || '').trim() !== id);
  return currentFiles.length !== before;
};

export const addCodeClipToStore = (clip) => {
  if (!clip || clip.kind !== 'code' || !clip.text) return;

  const detectedLang = clip.langHint || detectLanguage(String(clip.text || '')) || 'txt';

  const fmt = resolveFormat({
    kind: 'code',
    language: detectedLang,
    filename: clip.filename || '',
    title: '',
    mime: 'text/plain',
  });

  const defaultFilename = clip.filename || fmt.defaultName;

  const id = String(clip?.id || '').trim();
  if (!id) return;

  currentCodeClips.push({
    id,
    kind: 'code',
    text: String(clip.text),
    langHint: detectedLang,
    source: clip.source || 'paste',
    filename: defaultFilename,
    __seq: ++__seqCounter,
  });
};

export const findClipById = (id) => {
  const clipId = String(id || '').trim();
  if (!clipId) return null;
  return currentCodeClips.find(c => c.id === clipId) || null;
};

export const removeClipById = (id) => {
  const clipId = String(id || '').trim();
  if (!clipId) return false;
  const before = currentCodeClips.length;
  currentCodeClips = currentCodeClips.filter(c => c.id !== clipId);
  return currentCodeClips.length !== before;
};

export const clearQueueState = () => {
  currentFiles = [];
  currentCodeClips = [];
};

export const clearFilesState = () => { currentFiles = []; };
export const clearClipsState = () => { currentCodeClips = []; };

export const hasPendingAttachments = () => (currentFiles.length + currentCodeClips.length) > 0;

export const collectAttachments = () => ({
  files: getCurrentFiles(),
  codeClips: getCurrentCodeClips(),
});

