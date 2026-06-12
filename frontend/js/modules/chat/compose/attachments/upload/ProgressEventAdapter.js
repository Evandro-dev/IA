// frontend/js/modules/chat/compose/attachments/upload/ProgressEventAdapter.js

/**
 * Mapeia eventos do upload para progresso (0-100%)
 */
export class ProgressEventAdapter {
  /**
   * @param {number} totalChunks - Número total de chunks
   */
  constructor(totalChunks) {
    this.totalChunks = totalChunks;
    this.sentChunks = 0;
  }

  /**
   * Chunk enviado com sucesso
   * @returns {number} Porcentagem atual (0-100)
   */
  onChunkSent() {
    this.sentChunks++;
    
    // 5% base para create + 90% proporcional aos chunks + 5% para complete
    const chunkProgress = (this.sentChunks / this.totalChunks) * 90;
    return 5 + chunkProgress;
  }

  /**
   * Upload iniciado (create chamado)
   * @returns {number} 5%
   */
  onStarted() {
    return 5;
  }

  /**
   * Todos chunks enviados, aguardando complete
   * @returns {number} 95%
   */
  onAllChunksSent() {
    return 95;
  }

  /**
   * Upload completo
   * @returns {number} 100%
   */
  onComplete() {
    return 100;
  }

  /**
   * Upload falhou ou foi cancelado
   * @returns {number} Progresso atual (congelado)
   */
  onErrorOrCancel() {
    return 5 + (this.sentChunks / this.totalChunks) * 90;
  }

  /**
   * Reseta o contador (para retry)
   */
  reset() {
    this.sentChunks = 0;
  }
}