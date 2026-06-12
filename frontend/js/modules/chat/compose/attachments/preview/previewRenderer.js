/**
 * @file frontend\js\modules\chat\compose\attachments\preview\previewRenderer.js
 *
 * Renderer do preview do composer (Ã¡rea â€œembaixoâ€, antes de enviar).
 *
 * Responsabilidades:
 * - Ler snapshot do store (getCurrentFiles/getCurrentCodeClips).
 * - Garantir IDs locais (ensureFileUID) para arquivos (file.__uid e file.__seq).
 * - Montar/reconciliar DOM do preview (diff simples via replaceChildrenSmart).
 * - Ler UploadInstance jÃ¡ preparada no upload layer.
 * - Usar caches (__imgCache/__docCache/__clipCache) para reutilizar nÃ³s entre renders.
 *
 * ObservaÃ§Ã£o:
 * - Este renderer assume que file.__uid Ã© o attachmentId canÃ´nico do frontend.
 * - A remoÃ§Ã£o no preview do composer chama removeCurrentFile/removeCodeClip (destroy ops).
 */
import { createPreviewItem } from '../../../components/PreviewItem/PreviewItem.js';
import { createArchivePastePreview } from '../../../components/ArchivePastePreview/ArchivePastePreview.js';
import { telemetry } from '../../../telemetry/telemetry.js';

import { __imgCache, __docCache, __clipCache } from './previewCaches.js';
import { requestPreviewUpdate, setRenderFn } from './previewScheduler.js';

import {
  ensureFileUID,
  getCurrentFiles,
  getCurrentCodeClips,
} from '../store/filesStore.js';

import {
  getUploadForFile,
} from '../upload/uploadFacade.js';

import {
  removeCurrentFile,
  removeCodeClip,
} from '../destroy/attachmentOps.js';

function classifyPreviewKind(file) {
  const t = String(file?.type || '').toLowerCase();
  return (t && t.startsWith('image/')) ? 'image' : 'attachment';
}

function replaceChildrenSmart(container, orderedNodes, keepSet) {
  Array.from(container.children).forEach((child) => {
    if (!keepSet.has(child)) container.removeChild(child);
  });

  let cursor = container.firstChild;
  for (const node of orderedNodes) {
    if (node === cursor) {
      cursor = cursor?.nextSibling || null;
      continue;
    }
    container.insertBefore(node, cursor);
  }
}

function ensureRootClass(node, cls) {
  try {
    if (node && cls && !node.classList.contains(cls)) node.classList.add(cls);
  } catch {}
}

function __renderFilePreview(filePreview) {
  try {
    telemetry.emit('preview.render.start', {
      fileCount: getCurrentFiles().length,
      clipCount: getCurrentCodeClips().length,
    });
  } catch {}

  if (!filePreview) {
    try { telemetry.emit('preview.element.missing', {}); } catch {}
    return;
  }

  const files = getCurrentFiles();
  const clips = getCurrentCodeClips();

  const hasAnything = files.length > 0 || clips.length > 0;
  filePreview.classList.toggle('active', hasAnything);
  if (!hasAnything) {
    filePreview.innerHTML = '';
    return;
  }

  const items = [];
  for (const f of files) {
    ensureFileUID(f);
    items.push({ type: classifyPreviewKind(f), seq: f.__seq ?? 0, file: f });
  }
  for (const clip of clips) {
    items.push({ type: 'clip', seq: clip.__seq ?? 0, clip });
  }
  items.sort((a, b) => (a.seq - b.seq));

  const orderedNodes = [];

  for (const it of items) {
    if (it.type === 'image') {
      const file = ensureFileUID(it.file);
      const uid = String(file?.__uid || '').trim();
      if (!uid) continue;

      let cell = __imgCache.get(uid);
      if (!cell) {
        const url = URL.createObjectURL(file);
        const uploadInstance = getUploadForFile(uid);

        const { root, img } = createPreviewItem({
          src: url,
          alt: `Preview ${file.name || ''}`,
          removable: true,
          uploadInstance,
          file,
          fileUID: uid,
          onRemove: async (node) => {
            await removeCurrentFile(uid, node);
          },
        });

        cell = { root, img, url };
        __imgCache.set(uid, cell);
      }

      ensureRootClass(cell.root, 'preview-item');
      orderedNodes.push(cell.root);
      continue;
    }

    if (it.type === 'attachment') {
      const file = ensureFileUID(it.file);
      const uid = String(file?.__uid || '').trim();
      if (!uid) continue;

      let node = __docCache.get(uid);
      if (!node) {
        const uploadInstance = getUploadForFile(uid);

        node = createArchivePastePreview({
          file,
          filename: file.name || '',
          mime: file.type || '',
          uploadInstance,
          attachmentId: uid,
          onRemove: async (n) => {
            await removeCurrentFile(uid, n);
          },
        });
        __docCache.set(uid, node);
      }

      ensureRootClass(node, 'archive-preview');
      orderedNodes.push(node);
      continue;
    }

    if (it.type === 'clip') {
      const clip = it.clip;
      const clipId = String(clip?.id || '').trim();
      if (!clipId) continue;

      let node = __clipCache.get(clipId);
      if (!node) {
        const uploadInstance = getUploadForFile(clipId);

        node = createArchivePastePreview({
          code: clip.text,
          langHint: clip.langHint || 'txt',
          filename: clip.filename || '',
          clipId,
          uploadInstance,
          onRemove: async (n) => {
            await removeCodeClip(clipId, n);
          },
        });

        __clipCache.set(clipId, node);
      }

      ensureRootClass(node, 'archive-preview');
      orderedNodes.push(node);
    }
  }

  const keepSet = new Set(orderedNodes);
  replaceChildrenSmart(filePreview, orderedNodes, keepSet);
}

export const updateFilePreview = (filePreview) => {
  requestPreviewUpdate(filePreview);
};

// registra o render no scheduler (evita ciclos)
setRenderFn(__renderFilePreview);

