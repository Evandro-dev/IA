// frontend/js/services/api/openAI/platformsAPI/filesAPI/DELETE/delete_file/deleteFile.js
import { filesClient } from '../../client_files.js';

/**
 * Deleta um arquivo da OpenAI
 * @param {string} fileId - ID do arquivo
 * @param {Object} options - Opções da requisição
 * @returns {Promise<void>}
 */
export async function deleteFile(fileId, options = {}) {
  return filesClient.delete(`/files/${fileId}`, options);
}