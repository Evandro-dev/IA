/**
 * @file frontend\js\modules\chat\compose\attachments\upload\uploadFacade.js
 *
 * FaÃ§ade do upload manager.
 * - Wrapper fino em cima do globalUploadManager.
 * - NÃ£o inicia upload automaticamente; apenas cria/consulta.
 *
 * ConvenÃ§Ãµes:
 * - fileUID Ã© o ID canÃ´nico local (attachmentId = file.__uid ou clipId).
 * - UploadInstance pode expor getState() com { state, progress, fileId, uploadId, ... }.
 */
import { globalUploadManager } from './UploadManager.js';
import { isAIEnabled } from '../../../../../tests/aiToggle.js';

export const createUploadForFile = (file, fileUID, options = {}) => {
  if (!isAIEnabled()) {
    console.warn('uploadFacade: AI disabled, skipping creation for', fileUID);
    return null;
  }
  return globalUploadManager.createUpload(file, fileUID, options);
};

export const getUploadForFile = (fileUID) => {
  return globalUploadManager.getUpload(fileUID);
};

