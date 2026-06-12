// frontend/js/services/api/openAI/platformsAPI/filesAPI/GET/retrieve_file/retrieveFile.js
import { filesClient } from '../../../../client.js';

/**
 * Recupera metadados de um arquivo
 * @param {string} fileId - ID do arquivo
 * @param {Object} options - Opções da requisição
 * @returns {Promise<Object>} Metadados do arquivo
 */
export async function retrieveFile(fileId, options = {}) {
  return filesClient.get(`/files/${fileId}`, options);
}