// frontend/js/modules/chat/compose/attachments/upload/OpenAICoordinator.js

// Importa as funções da OpenAI que já temos
import { createUpload } from '../../../../../services/api/openAI/platformsAPI/uploadsAPI/POST/create_upload/create.js';
import { addPart } from '../../../../../services/api/openAI/platformsAPI/uploadsAPI/POST/add_upload_part/addPart.js';
import { completeUpload } from '../../../../../services/api/openAI/platformsAPI/uploadsAPI/POST/complete_upload/complete.js';
import { cancelUpload } from '../../../../../services/api/openAI/platformsAPI/uploadsAPI/POST/cancel_upload/cancel.js';
import { deleteFile } from '../../../../../services/api/openAI/platformsAPI/filesAPI/DELETE/delete_file/deleteFile.js';

/**
 * Orquestrador simplificado para API OpenAI
 * 
 * IMPORTANTE: NÃO emite telemetria de openai.* aqui!
 * Eventos da OpenAI devem vir do BACKEND via WebSocket, não do frontend.
 * O frontend só emite eventos de UPLOAD (estados locais).
 */
export class OpenAICoordinator {
  /**
   * Inicia um upload na OpenAI
   * @param {File} file - Arquivo a ser enviado
   * @returns {Promise<string>} uploadId
   */
  async start(file) {
    const payload = {
      filename: file.name,
      bytes: file.size,
      mime_type: file.type || 'application/octet-stream',
      purpose: 'user_data' // ou outro propósito conforme configuração
    };
    
    const response = await createUpload(payload);
    
    // Backend emits openai.upload.create.response via WebSocket
    // Backend retorna { success: true, upload_id: "...", data: {...} }
    // Ou resposta direta da OpenAI com { id: "..." }
    const uploadId = response.upload_id || response.id || response.data?.id;
    
    if (!uploadId) {
      throw new Error(`Failed to create upload: ${JSON.stringify(response)}`);
    }
    
    return uploadId;
  }

  /**
   * Envia um chunk para o upload
   * @param {string} uploadId - ID do upload
   * @param {Blob} chunk - Dados do chunk
   * @param {number} index - Índice do chunk (0-based)
   * @param {AbortSignal} [signal] - Signal para abortar a requisição
   * @returns {Promise<string|null>} partId ou null se foi cancelado/abortado
   */
  async uploadChunk(uploadId, chunk, index, signal = null) {
    // Se signal estiver abortado, retornar null (cancelamento intencional)
    if (signal?.aborted) {
      return null;
    }
    
    try {
      const response = await addPart(uploadId, chunk, { signal });
      
      // Se response é null, significa AbortError foi tratado - retornar null
      if (response === null) {
        return null;
      }
      
      // Backend emits openai.upload.part.response via WebSocket
      // Validação: partId deve estar na resposta
      const partId = response?.id || response?.part_id;
      if (!partId) {
        throw new Error(`uploadChunk falhou: response sem id válido. Response: ${JSON.stringify(response)}`);
      }
      
      return partId;
    } catch (error) {
      // Erros reais (não AbortError) precisam ser relançados
      // Especialmente erros 400 do OpenAI indicando upload já cancelado
      throw error;
    }
  }

  /**
   * Completa o upload com todos os chunks
   * @param {string} uploadId - ID do upload
   * @param {Array<string>} partIds - IDs de todos os chunks enviados
   * @returns {Promise<string>} fileId
   */
  async finish(uploadId, partIds) {
    // Validação: todos os partIds devem ser válidos
    if (!Array.isArray(partIds) || partIds.length === 0) {
      throw new Error(`finish chamado com partIds inválido: ${JSON.stringify(partIds)}`);
    }
    if (partIds.some(id => !id)) {
      throw new Error(`finish chamado com partIds contendo valores vazios: ${JSON.stringify(partIds)}`);
    }
    
    const response = await completeUpload(uploadId, partIds);
    
    // Backend emits openai.upload.complete.response via WebSocket
    // Validação: fileId deve estar na resposta
    const fileId = response?.file_id || response?.id;
    if (!fileId) {
      throw new Error(`finish falhou: response sem file_id válido. Response: ${JSON.stringify(response)}`);
    }
    
    return fileId;
  }

  /**
   * Cancela um upload em andamento
   * Nota: Se o upload já está em estado CANCELLED ou COMPLETED, não falha (gracioso)
   * @param {string} uploadId - ID do upload
   */
  async cancel(uploadId) {
    try {
      const response = await cancelUpload(uploadId);
      
      // Backend emits openai.upload.cancel.response via WebSocket
    } catch (error) {
      // Se já está cancelado ou completado, não é erro real - apenas log
      const errorMessage = error?.message || String(error);
      
      if (error?.status === 400 && (
        errorMessage.includes('already in a cancelled state') ||
        errorMessage.includes('already in a completed state')
      )) {
        // Upload already in terminal state
        // Backend will emit appropriate event via WebSocket
      } else {
        // Erros reais, propagar
        throw error;
      }
    }
  }

  /**
   * Deleta um arquivo já enviado
   * @param {string} fileId - ID do arquivo
   */
  async delete(fileId) {
    const response = await deleteFile(fileId);
    
    // Backend emits openai.file.delete.response via WebSocket
  }
}