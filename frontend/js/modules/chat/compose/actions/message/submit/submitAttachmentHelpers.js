import { getUploadForFile } from '../../../attachments/state/FilesState.js';
import { normalizeLanguage } from '../../../../lib/lang/detector.js';

export function fileToDataUrl(file) {
  return new Promise((resolve, reject) => {
    try {
      const reader = new FileReader();
      reader.onerror = () => reject(reader.error || new Error('FileReader error'));
      reader.onload = () => resolve(String(reader.result || ''));
      reader.readAsDataURL(file);
    } catch (error) {
      reject(error);
    }
  });
}

export function requireNonEmptyId(value, label) {
  const nextValue = String(value || '').trim();
  if (!nextValue) throw new Error(`${label} e obrigatorio (modo fail-fast).`);
  return nextValue;
}

export function collectOpenAIFileIdsStrict(files, codeClips) {
  const ids = [];

  for (const file of files) {
    const attachmentId = requireNonEmptyId(file?.__uid, 'attachmentId');
    const upload = getUploadForFile(attachmentId);

    if (!upload || typeof upload.getState !== 'function') {
      throw new Error(`Upload nao encontrado para "${file?.name || attachmentId}".`);
    }

    const state = upload.getState() || {};
    const uploadState = String(state.state || '').trim();
    const fileId = String(state.fileId || '').trim();

    if (uploadState !== 'completed' || !fileId) {
      throw new Error(`Upload ainda nao concluido para "${file?.name || attachmentId}" (state: ${uploadState || 'unknown'}).`);
    }

    ids.push(fileId);
  }

  for (const clip of codeClips) {
    const clipId = requireNonEmptyId(clip?.id, 'clipId');
    const upload = getUploadForFile(clipId);

    if (!upload || typeof upload.getState !== 'function') {
      throw new Error(`Upload nao encontrado para clip "${clip?.filename || clipId}".`);
    }

    const state = upload.getState() || {};
    const uploadState = String(state.state || '').trim();
    const fileId = String(state.fileId || '').trim();

    if (uploadState !== 'completed' || !fileId) {
      throw new Error(`Upload ainda nao concluido para clip "${clip?.filename || clipId}" (state: ${uploadState || 'unknown'}).`);
    }

    ids.push(fileId);
  }

  return ids;
}

export function buildUserMessageItems(files, codeClips) {
  const items = [];

  for (const file of files) {
    const attachmentId = requireNonEmptyId(file?.__uid, 'attachmentId');
    const mime = String(file?.type || '').toLowerCase();

    if (mime.startsWith('image/')) {
      items.push({
        kind: 'image',
        attachmentId,
        src: URL.createObjectURL(file),
        file,
        filename: file?.name || '',
        mime,
      });
      continue;
    }

    items.push({
      kind: 'doc',
      attachmentId,
      file,
      filename: file?.name || '',
      mime,
    });
  }

  for (const clip of codeClips) {
    const clipId = requireNonEmptyId(clip?.id, 'clipId');
    items.push({
      kind: 'code',
      clipId,
      code: clip.text,
      langHint: normalizeLanguage(String(clip.langHint || 'txt')) || 'txt',
      filename: clip.filename || '',
    });
  }

  return items;
}

export async function buildDisabledAIAssets(files) {
  const base64Images = [];
  const base64Files = [];

  for (const file of files) {
    const mime = String(file?.type || '').toLowerCase();
    if (mime.startsWith('image/')) {
      try {
        base64Images.push(await fileToDataUrl(file));
      } catch {
        base64Images.push('data:,');
      }
      continue;
    }

    base64Files.push(`${file?.name || 'file'}|${mime || 'application/octet-stream'}|${file?.size || 0}`);
  }

  return { base64Images, base64Files };
}
