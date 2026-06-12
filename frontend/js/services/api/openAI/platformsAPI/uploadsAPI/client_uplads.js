// frontend\js\services\api\openAI\platformsAPI\uploadsAPI\client_uplads.js
const BASE_URL = '/uploads';

/**
 * Cliente HTTP para Uploads API
 */
export const uploadsClient = {
  /**
   * Realiza requisição POST
   * @param {string} endpoint - Endpoint (ex: "", "123/parts", "123/complete")
   * @param {Object|FormData|null} data - Dados para enviar
   * @param {Object} options - Opções adicionais
   * @returns {Promise<Object>} Resposta JSON
   */
  async post(endpoint, data = null, options = {}) {
    const url = endpoint ? `${BASE_URL}/${endpoint}` : BASE_URL;
    
    // Configura headers
    const headers = {
      'Accept': 'application/json',
      ...options.headers,
    };
    
    let body = data;
    
    // Se for FormData, não setar Content-Type (browser faz automaticamente)
    if (data && data instanceof FormData) {
      // FormData - usado para upload de partes
      body = data;
    } else if (data && typeof data === 'object') {
      // JSON - usado para create, complete, cancel
      headers['Content-Type'] = 'application/json';
      body = JSON.stringify(data);
    }
    
    try {
      // Se o signal já foi abortado ANTES de fazer fetch, retornar null imediatamente
      // Isso previne que o fetch seja feito desnecessariamente
      if (options.signal?.aborted) {
        return null;
      }
      
      const response = await fetch(url, {
        method: 'POST',
        headers,
        body,
        ...options,
      });
      
      // Se signal foi abortado DEPOIS do fetch completar mas ANTES de responder,
      // abortController.abort() ainda pode ter sido chamado durante response handling
      if (options.signal?.aborted) {
        return null;
      }
      
      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`HTTP ${response.status}: ${errorText}`);
      }
      
      return await response.json();
    } catch (error) {
      // AbortError é TRATADO como sucesso silencioso - não é erro
      // Significa que a operação foi cancelada intencionalmente pelo usuário
      if (error?.name === 'AbortError') {
        // Não relançar - tratado como cancelamento bem-sucedido
        return null;
      }
      // Apenas outros erros são relançados como erros reais
      console.error('Upload API Error:', error);
      throw error;
    }
  },
  
  /**
   * Realiza requisição GET (para upload events)
   * @param {string} endpoint - Endpoint
   * @param {Object} options - Opções
   * @returns {Promise<Object>} Resposta JSON
   */
  async get(endpoint, options = {}) {
    const url = `${BASE_URL}/${endpoint}`;
    
    const headers = {
      'Accept': 'application/json',
      ...options.headers,
    };
    
    try {
      // Se o signal já foi abortado ANTES de fazer fetch, retornar null imediatamente
      if (options.signal?.aborted) {
        return null;
      }
      
      const response = await fetch(url, {
        method: 'GET',
        headers,
        ...options,
      });
      
      // Se signal foi abortado DEPOIS do fetch completar
      if (options.signal?.aborted) {
        return null;
      }
      
      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`HTTP ${response.status}: ${errorText}`);
      }

      return await response.json();
    } catch (error) {
      // AbortError é TRATADO como sucesso silencioso - não é erro
      if (error?.name === 'AbortError') {
        return null;
      }
      console.error('Upload API Error:', error);
      throw error;
    }
  },
};