// frontend\js\modules\chat\compose\attachments\upload\uploadOrchestrator.js

/**
 * Inicia uploads jÃ¡ preparados e, quando necessÃ¡rio, garante a preparaÃ§Ã£o
 * antes do start.
 *
 * - Para arquivos: fileUID = file.__uid
 * - Para clips: fileUID = clip.id
 */
import { isAIEnabled } from '../../../../../tests/aiToggle.js';
import { ensureUploadPrepared, ensureUploadsPrepared } from './uploadPreparation.js';
import { getUploadForFile } from './uploadFacade.js';

export function ensureUploadsStarted({ files = [], codeClips = [] } = {}) {
  if (!isAIEnabled()) {
    // nada de uploads quando IA desligada
    return;
  }
  ensureUploadsPrepared({ files, codeClips });

  for (const f of Array.isArray(files) ? files : []) {
    const uid = String(f?.__uid || '').trim();
    if (!uid) continue;
    ensureSingleUploadStarted(uid);
  }

  for (const clip of Array.isArray(codeClips) ? codeClips : []) {
    const clipId = String(clip?.id || '').trim();
    if (!clipId) continue;
    ensureSingleUploadStarted(clipId);
  }
}

/**
 * Inicia upload se existir (ou cria se nÃ£o existir e 'file' foi fornecido).
 */
export function ensureSingleUploadStarted(fileUID, file, options = {}) {
  const uid = String(fileUID || '').trim();
  if (!uid) return;

  if (!isAIEnabled()) {
    return; // nÃ£o inicia nada se ia desligada
  }

  let upload = getUploadForFile(uid);
  if (!upload) {
    upload = ensureUploadPrepared(uid, file, options);
  }
  if (!upload) return;

  const st = upload?.getState?.();
  const state = String(st?.state || '').trim();

  // start() sÃ³ Ã© vÃ¡lido em PENDING; em outros estados, nÃ£o faz nada
  if (state === 'pending') {
    upload.start().catch(err => console.error('Falha ao iniciar upload:', err));
  }
}

