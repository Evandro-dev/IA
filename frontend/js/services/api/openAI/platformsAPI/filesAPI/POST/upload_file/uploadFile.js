// frontend/js/services/api/openAI/platformsAPI/filesAPI/POST/upload_file/uploadFile.js
import { filesClient } from '../../../../client.js';

/**
 * Upload direto de arquivo (para arquivos pequenos < 32MB)
 * @param {File} file - Arquivo para upload
 * @param {string} purpose - Propósito do upload
 * @param {Object} options - Opções da requisição
 * @returns {Promise<Object>} Resposta com file_id
 */
export async function uploadFile(file, purpose = 'user_data', options = {}) {
  const formData = new FormData();
  formData.append('file', file); // OpenAI espera campo "file"
  formData.append('purpose', purpose);
  
  return filesClient.post('/upload', formData, options);
}
