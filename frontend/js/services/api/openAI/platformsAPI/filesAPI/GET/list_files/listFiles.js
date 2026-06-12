// frontend/js/services/api/openAI/platformsAPI/filesAPI/GET/list_files/listFiles.js
import { filesClient } from '../../../../client.js';

/**
 * Lista arquivos na OpenAI
 * @param {Object} params - Parâmetros de filtro
 * @param {string} params.purpose - Filtrar por propósito
 * @param {number} params.limit - Limite de resultados
 * @param {string} params.after - Cursor para paginação
 * @param {string} params.order - Ordenação (asc ou desc)
 * @param {Object} options - Opções da requisição
 * @returns {Promise<Object>} Lista de arquivos
 */
export async function listFiles(params = {}, options = {}) {
  const queryParams = new URLSearchParams();
  
  if (params.purpose) queryParams.append('purpose', params.purpose);
  if (params.limit) queryParams.append('limit', params.limit.toString());
  if (params.after) queryParams.append('after', params.after);
  if (params.order) queryParams.append('order', params.order);
  
  const queryString = queryParams.toString();
  const endpoint = `/files${queryString ? `?${queryString}` : ''}`;
  
  return filesClient.get(endpoint, options);
}