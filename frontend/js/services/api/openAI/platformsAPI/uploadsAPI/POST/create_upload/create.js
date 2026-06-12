// frontend/js/services/api/openAI/platformsAPI/uploadsAPI/POST/create_upload/create.js
import { uploadsClient } from '../../client_uplads.js';

/**
 * Cria um novo upload na OpenAI
 * @param {Object} payload - Dados do upload
 * @param {string} payload.filename - Nome do arquivo
 * @param {number} payload.bytes - Tamanho em bytes
 * @param {string} payload.mime_type - Tipo MIME
 * @param {string} payload.purpose - Propósito do upload
 * @param {Object} options - Opções da requisição
 * @returns {Promise<Object>} Resposta da OpenAI
 */
export async function createUpload(payload, options = {}) {
  return uploadsClient.post('', payload, options);
}
