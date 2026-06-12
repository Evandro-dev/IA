// frontend/js/services/api/openAI/platformsAPI/uploadsAPI/POST/cancel_upload/cancel.js
import { uploadsClient } from '../../client_uplads.js';

/**
 * Cancela um upload em andamento
 * @param {string} uploadId - ID do upload
 * @param {Object} options - Opções da requisição
 * @returns {Promise<void>}
 */
export async function cancelUpload(uploadId, options = {}) {
  // Note: backend espera JSON vazio
  return uploadsClient.post(`${uploadId}/cancel`, {}, options);
}