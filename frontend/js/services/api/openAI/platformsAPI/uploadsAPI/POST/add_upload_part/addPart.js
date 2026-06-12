// frontend/js/services/api/openAI/platformsAPI/uploadsAPI/POST/add_upload_part/addPart.js
import { uploadsClient } from '../../client_uplads.js';

/**
 * Adiciona uma parte (chunk) ao upload
 * @param {string} uploadId - ID do upload
 * @param {Blob} chunk - Dados binários da parte
 * @param {Object} options - Opções da requisição (pode conter { signal: AbortSignal })
 * @returns {Promise<Object>} Resposta com part_id
 */
export async function addPart(uploadId, chunk, options = {}) {
  const formData = new FormData();
  formData.append('data', chunk); // OpenAI espera campo "data"
  
  return uploadsClient.post(`${uploadId}/parts`, formData, options);
}