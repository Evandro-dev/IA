// frontend/js/modules/chat/compose/attachments/upload/UploadManager.js

import { UploadInstance } from './UploadInstance.js';
import { telemetry } from '../../../telemetry/telemetry.js';
import { isAIEnabled } from '../../../../../tests/aiToggle.js';

/**
 * Gerenciador centralizado de uploads
 * Mantém múltiplas UploadInstance em um registro único
 */
export class UploadManager {
  constructor() {
    this.uploads = new Map(); // fileUID -> UploadInstance

    // Emite evento de inicialização apenas uma vez
    if (!window.__uploadManagerInitialized) {
      window.__uploadManagerInitialized = true;
      try { telemetry.emit('upload.manager.initialized', {}); } catch (e) {}
    }
  }

  /**
   * Cria uma nova UploadInstance para um arquivo
   * @param {File} file - Arquivo a ser enviado
   * @param {string} fileUID - ID único do arquivo (para rastreamento)
   * @param {Object} options - Opções adicionais
   * @returns {UploadInstance} Instância de upload criada
   */
  createUpload(file, fileUID, options = {}) {
    if (!file || !fileUID) {
      throw new Error('File e fileUID são obrigatórios para criar upload');
    }

    // Se já existe, retorna a existente
    if (this.uploads.has(fileUID)) {
      return this.uploads.get(fileUID);
    }

    const uploadInstance = new UploadInstance(file, options);
    this.uploads.set(fileUID, uploadInstance);
    try { telemetry.emit('upload.manager.create', { fileUID, name: file?.name, size: file?.size }); } catch (e) {}

    return uploadInstance;
  }

  /**
   * Obtém a UploadInstance associada a um arquivo
   * @param {string} fileUID - ID único do arquivo
   * @returns {UploadInstance|null}
   */
  getUpload(fileUID) {
    return this.uploads.get(fileUID) || null;
  }

  /**
   * Inicia o upload de um arquivo
   * @param {string} fileUID - ID único do arquivo
   * @returns {Promise<void>}
   */
  async startUpload(fileUID) {
    if (!isAIEnabled()) {
      console.warn('UploadManager: AI disabled, skipping startUpload for', fileUID);
      return Promise.resolve();
    }

    const uploadInstance = this.uploads.get(fileUID);
    if (!uploadInstance) {
      throw new Error(`Nenhum upload encontrado para ${fileUID}`);
    }
    try { telemetry.emit('upload.manager.start', { fileUID }); } catch (e) {}
    return uploadInstance.start();
  }

  /**
   * Cancela/deleta um upload
   * @param {string} fileUID - ID único do arquivo
   * @returns {Promise<void>}
   */
  async cancelUpload(fileUID) {
    const uploadInstance = this.uploads.get(fileUID);
    if (!uploadInstance) {
      throw new Error(`Nenhum upload encontrado para ${fileUID}`);
    }
    try { telemetry.emit('upload.manager.cancel', { fileUID }); } catch (e) {}
    return uploadInstance.cancelOrDelete();
  }

  /**
   * Remove um upload do registro
   * @param {string} fileUID - ID único do arquivo
   */
  removeUpload(fileUID) {
    this.uploads.delete(fileUID);
    try { telemetry.emit('upload.manager.remove', { fileUID }); } catch (e) {}
  }

  /**
   * Obtém estado de um upload
   * @param {string} fileUID - ID único do arquivo
   * @returns {Object|null}
   */
  getUploadState(fileUID) {
    const uploadInstance = this.uploads.get(fileUID);
    return uploadInstance ? uploadInstance.getState() : null;
  }

  /**
   * Obtém todos os uploads em progresso
   * @returns {Array<{fileUID, state, progress, fileId, uploadId, error}>}
   */
  getActiveUploads() {
    const active = [];
    for (const [fileUID, uploadInstance] of this.uploads.entries()) {
      const state = uploadInstance.getState();
      active.push({ fileUID, ...state });
    }
    return active;
  }

  /**
   * Limpa todos os uploads (ao descartar attachments)
   */
  clearAll() {
    this.uploads.clear();
    try { telemetry.emit('upload.manager.clearAll', {}); } catch (e) {}
  }
}

// Instância global singleton
export const globalUploadManager = new UploadManager();
