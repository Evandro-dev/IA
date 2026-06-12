// frontend/js/services/api/openAI/platformsAPI/uploadsAPI/POST/complete_upload/complete.js
import { uploadsClient } from '../../client_uplads.js';

/**
 * Completa um upload com a lista de part_ids
 * @param {string} uploadId - ID do upload
 * @param {string[]} partIds - Lista ordenada de part IDs
 * @param {string|null} md5 - Checksum MD5 (opcional)
 * @param {Object} options - Opções da requisição
 * @returns {Promise<Object>} Resposta com file_id
 */
export async function completeUpload(uploadId, partIds, md5 = null, options = {}) {
  const payload = { part_ids: partIds };
  if (md5) payload.md5 = md5;
  
  return uploadsClient.post(`${uploadId}/complete`, payload, options);
}