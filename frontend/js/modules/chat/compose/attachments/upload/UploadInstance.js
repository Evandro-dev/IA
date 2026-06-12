// frontend/js/modules/chat/compose/attachments/upload/UploadInstance.js

import { createChunks } from './chunker.js';
import { OpenAICoordinator } from './OpenAICoordinator.js';
import { ProgressEventAdapter } from './ProgressEventAdapter.js';
import { telemetry } from '../../../telemetry/telemetry.js';

export const UPLOAD_STATES = {
  PENDING: 'pending',
  CREATING: 'creating',
  UPLOADING: 'uploading',
  COMPLETING: 'completing',
  COMPLETED: 'completed',
  ERROR: 'error',
  CANCELLED: 'cancelled'
};

/**
 * Gerencia o upload de um único arquivo
 */
export class UploadInstance {
  /**
   * @param {File} file - Arquivo a ser enviado
   * @param {Object} options - Opções
   * @param {number} [options.chunkSize] - Tamanho do chunk (padrão: 5MB)
   */
  constructor(file, options = {}) {
    this.file = file;
    this.chunkSize = options.chunkSize || 5 * 1024 * 1024;
    
    // Estado interno
    this.state = UPLOAD_STATES.PENDING;
    this.progress = 0;
    this.uploadId = null;
    this.fileId = null;
    this.partIds = [];
    this.error = null;
    
    // Componentes
    this.chunks = [];
    this.coordinator = new OpenAICoordinator();
    this.progressAdapter = null;
    
    // Controle de cancelamento
    this.abortController = new AbortController();
    this.currentUploadPromise = null;  // Promise do upload em andamento
    
    // Callbacks
    this.onProgressCallbacks = [];
    this.onCompleteCallbacks = [];
    this.onErrorCallbacks = [];
    this.onCancelCallbacks = [];

    // Telemetry: instance created
    telemetry.emit?.('upload.instance.created', { name: file?.name, size: file?.size, type: file?.type });
  }

  /**
   * Inicia o upload
   */
  async start() {
    if (this.state !== UPLOAD_STATES.PENDING) {
      throw new Error('Upload já iniciado ou finalizado');
    }

    // Armazena a Promise para que cancelOrDelete possa aguardar
    this.currentUploadPromise = this._performUpload();
    return this.currentUploadPromise;
  }

  /**
   * Executa o upload de forma interna (com suporte a abort)
   * @private
   */
  async _performUpload() {
    try {
      // 1. Divide arquivo
      this.chunks = createChunks(this.file, this.chunkSize);
      this.progressAdapter = new ProgressEventAdapter(this.chunks.length);
      
      // 2. Cria upload
      this.state = UPLOAD_STATES.CREATING;
      this._updateProgress(this.progressAdapter.onStarted());
      
      this.uploadId = await this.coordinator.start(this.file);
      telemetry.emit?.('upload.started', { uploadId: this.uploadId, name: this.file?.name });
      
      // 3. Envia cada chunk
      this.state = UPLOAD_STATES.UPLOADING;
      
      for (let i = 0; i < this.chunks.length; i++) {
        // Verifica se foi cancelado
        if (this.abortController.signal.aborted) {
          console.warn('Upload abortado pelo usuário durante chunk', i);
          this.state = UPLOAD_STATES.CANCELLED;
          return;
        }
        
        // Verifica se teve erro
        if (this.state === UPLOAD_STATES.ERROR) {
          return;  // Parar loop de chunks
        }
        
        const chunk = this.chunks[i];
        try {
          const partId = await this.coordinator.uploadChunk(this.uploadId, chunk, i, this.abortController.signal);
          
          // Se partId é null, significa que foi cancelado (AbortError foi tratado)
          if (partId === null) {
            this.state = UPLOAD_STATES.CANCELLED;
            return;
          }
          
          if (!partId) {
            throw new Error('uploadChunk retornou partId undefined');
          }
          this.partIds.push(partId);
          telemetry.emit?.('upload.part.sent', { uploadId: this.uploadId, partIndex: i, partId });
          
          // Atualiza progresso
          this._updateProgress(this.progressAdapter.onChunkSent());
        } catch (chunkError) {
          // Se foi abortado, não é um erro de verdade
          if (this.abortController.signal.aborted) {
            console.warn(`Upload chunk ${i} abortado`);
            this.state = UPLOAD_STATES.CANCELLED;
            return;
          }
          
          // ERRO REAL: OpenAI respondeu com erro (ex: 400 "already cancelled")
          // Isso significa que o upload foi cancelado externamente ou localmente
          console.warn(`Upload chunk ${i} falhou com erro real:`, chunkError.message);
          telemetry.emit?.('upload.chunk.error', { uploadId: this.uploadId, partIndex: i, error: String(chunkError) });
          
          // Se é erro 400 sobre upload cancelado, marcar como CANCELLED não ERROR
          if (chunkError.message?.includes('already in a cancelled state')) {
            this.state = UPLOAD_STATES.CANCELLED;
            return;
          }
          
          // Se um chunk falha com erro real, a OpenAI já marca o upload como CANCELLED automaticamente
          // Não tentamos cancelar novamente, apenas marcamos como ERROR e paramos
          this.state = UPLOAD_STATES.ERROR;
          this.error = chunkError;
          
          // Re-throw para que catch geral saiba
          throw chunkError;
        }
      }
      
      // 4. Completa upload
      this.state = UPLOAD_STATES.COMPLETING;
      this._updateProgress(this.progressAdapter.onAllChunksSent());
      
      this.fileId = await this.coordinator.finish(this.uploadId, this.partIds);
      telemetry.emit?.('upload.finished', { uploadId: this.uploadId, fileId: this.fileId });
      
      // 5. Finaliza
      this.state = UPLOAD_STATES.COMPLETED;
      this._updateProgress(this.progressAdapter.onComplete());
      this._notifyComplete();
      telemetry.emit?.('upload.completed', { uploadId: this.uploadId, fileId: this.fileId });
      
    } catch (error) {
      // AbortError é ESPERADO quando cancelamos - não é um erro real
      // Significa que a Promise foi abortada, não que falhou
      if (error?.name === 'AbortError' || this.abortController.signal.aborted) {
        // Garantir que estado está correto se foi abortado
        if (this.state !== UPLOAD_STATES.COMPLETED && this.state !== UPLOAD_STATES.CANCELLED) {
          this.state = UPLOAD_STATES.CANCELLED;
        }
        // Retornar normalmente - AbortError é não é erro em cancelamento
        return;
      }
      
      // Erros reais (não AbortError) são tratados como ERROR
      this.state = UPLOAD_STATES.ERROR;
      this.error = error;
      this._updateProgress(this.progressAdapter.onErrorOrCancel());
      this._notifyError(error);
      telemetry.emit?.('upload.error', { uploadId: this.uploadId, error: String(error) });
    }
  }

  /**
   * Cancela (se ainda enviando) ou deleta (se já completou)
   * Garante que qualquer parte em envio é abortada
   * Previne race condition: se o upload completar durante o cancelamento, deleta
   */
  async cancelOrDelete() {
    try {
      // Captura o estado ATUAL para evitar race condition
      let currentState = this.state;
      
      // Se já completou, deleta arquivo da OpenAI
      if (currentState === UPLOAD_STATES.COMPLETED && this.fileId) {
        try {
          await this.coordinator.delete(this.fileId);
          this.state = UPLOAD_STATES.CANCELLED;
          this._notifyCancel();
          telemetry.emit?.('upload.file.deleted', { uploadId: this.uploadId, fileId: this.fileId });
        } catch (error) {
          // AbortError é comportamento esperado - não logar como erro
          if (error?.name !== 'AbortError') {
            console.warn('Erro ao deletar arquivo:', error);
            telemetry.emit?.('upload.delete.error', { fileId: this.fileId, error: String(error) });
          }
        }
      }
      // Se ainda está enviando, cancelando ou teve erro, cancela upload em andamento
      else if (
        currentState === UPLOAD_STATES.CREATING ||
        currentState === UPLOAD_STATES.UPLOADING ||
        currentState === UPLOAD_STATES.COMPLETING ||
        currentState === UPLOAD_STATES.ERROR
      ) {
        // PASSO 1: Abortar o AbortController IMEDIATAMENTE
        // Isso causa qualquer fetch() em voo a lançar AbortError
        // Qualquer novo uploadChunk() verificará signal.aborted e retornará null
        if (!this.abortController.signal.aborted) {
          this.abortController.abort();
        }
        
        // PASSO 2: Aguardar a Promise do upload para garantir que foi parado
        // AbortError é ESPERADO aqui - significa que o upload foi abortado com sucesso
        if (this.currentUploadPromise) {
          try {
            await this.currentUploadPromise;
          } catch (error) {
            // AbortError é NOT an error - é o comportamento esperado quando cancelamos
            // Qualquer outro erro é inesperado e deve ser logado
            if (error?.name !== 'AbortError') {
              console.warn('Erro inesperado ao aguardar cancelamento do upload:', error);
            }
          }
        }
        
        // PASSO 3: Cancelar na OpenAI (informativo, pois já foi abortado localmente)
        if (this.uploadId && this.state !== UPLOAD_STATES.COMPLETED) {
          try {
            await this.coordinator.cancel(this.uploadId);
            telemetry.emit?.('upload.cancelled', { uploadId: this.uploadId });
          } catch (error) {
            if (error?.name !== 'AbortError') {
              console.warn('Erro ao cancelar upload na OpenAI:', error);
              telemetry.emit?.('upload.cancel.error', { uploadId: this.uploadId, error: String(error) });
            }
          }
        }
        
        // PASSO 4: Verificar se o estado mudou para COMPLETED enquanto aguardávamos
        // Isso evita tentar cancelar um upload que já completou
        if (this.state === UPLOAD_STATES.COMPLETED && this.fileId) {
          // O upload completou enquanto estávamos aguardando - deletar em vez de cancelar
          try {
            await this.coordinator.delete(this.fileId);
            telemetry.emit?.('upload.file.deleted.after.completion', { uploadId: this.uploadId, fileId: this.fileId });
          } catch (error) {
            if (error?.name !== 'AbortError') {
              console.warn('Erro ao deletar arquivo após race condition:', error);
              telemetry.emit?.('upload.delete.error', { fileId: this.fileId, error: String(error) });
            }
          }
          this.state = UPLOAD_STATES.CANCELLED;
          this._notifyCancel();
          return;
        }
        
        // Marcar como cancelado se ainda não foi marcado
        if (this.state !== UPLOAD_STATES.CANCELLED && this.state !== UPLOAD_STATES.COMPLETED) {
          this.state = UPLOAD_STATES.CANCELLED;
        }
        
        this._updateProgress(this.progressAdapter?.onErrorOrCancel?.() || 0);
        this._notifyCancel();
      }
    } catch (error) {
      // AbortError em cancelamento é NOT an error - é o comportamento esperado
      if (error?.name !== 'AbortError') {
        console.warn('Erro fatal em cancelOrDelete:', error);
        telemetry.emit?.('upload.cancel.fatal.error', { error: String(error) });
      }
    }
  }

  /**
   * Obtém estado atual
   */
  getState() {
    return {
      state: this.state,
      progress: this.progress,
      uploadId: this.uploadId,
      fileId: this.fileId,
      error: this.error
    };
  }

  /**
   * Registra callback para progresso
   */
  onProgress(callback) {
    this.onProgressCallbacks.push(callback);
    return () => {
      const index = this.onProgressCallbacks.indexOf(callback);
      if (index > -1) this.onProgressCallbacks.splice(index, 1);
    };
  }

  /**
   * Registra callback para conclusão
   */
  onComplete(callback) {
    this.onCompleteCallbacks.push(callback);
    return () => {
      const index = this.onCompleteCallbacks.indexOf(callback);
      if (index > -1) this.onCompleteCallbacks.splice(index, 1);
    };
  }

  /**
   * Registra callback para erro
   */
  onError(callback) {
    this.onErrorCallbacks.push(callback);
    return () => {
      const index = this.onErrorCallbacks.indexOf(callback);
      if (index > -1) this.onErrorCallbacks.splice(index, 1);
    };
  }

  /**
   * Registra callback para cancelamento
   */
  onCancel(callback) {
    this.onCancelCallbacks.push(callback);
    return () => {
      const index = this.onCancelCallbacks.indexOf(callback);
      if (index > -1) this.onCancelCallbacks.splice(index, 1);
    };
  }

  // Métodos privados
  _updateProgress(percentage) {
    this.progress = Math.min(100, Math.max(0, Math.round(percentage)));
    this.onProgressCallbacks.forEach(cb => cb(this.progress));
    telemetry.emit?.('upload.progress', { uploadId: this.uploadId, progress: this.progress });
  }

  _notifyComplete() {
    this.onCompleteCallbacks.forEach(cb => cb(this.fileId));
  }

  _notifyError(error) {
    this.onErrorCallbacks.forEach(cb => cb(error));
  }

  _notifyCancel() {
    this.onCancelCallbacks.forEach(cb => cb());
  }
}