// frontend/js/services/api/openAI/platformsAPI/filesAPI/GET/retrieve_file_content/retrieveFileContent.js
import { filesClient } from '../../../../client.js';

/**
 * Baixa o conteúdo de um arquivo
 * @param {string} fileId - ID do arquivo
 * @param {Object} options - Opções da requisição
 * @returns {Promise<Blob>} Conteúdo do arquivo
 */
export async function retrieveFileContent(fileId, options = {}) {
  const response = await filesClient.get(`/files/${fileId}/content`, {
    ...options,
    headers: {
      ...options.headers,
      'Accept': 'application/octet-stream'
    }
  });
  
  return response.blob();
}