// frontend/js/modules/chat/compose/attachments/upload/chunker.js

const DEFAULT_CHUNK_SIZE = 5 * 1024 * 1024; // 5MB
const MIN_CHUNK_SIZE = 256 * 1024;          // 256KB (piso quando o arquivo já é "grande")
const MIN_CHUNKS = 3;                       // Alvo mínimo de partes (quando possível)

function assertFile(file) {
  if (!file || !(file instanceof File)) {
    throw new Error('Arquivo inválido para divisão');
  }
}

function effectiveChunkSizeFor(file, chunkSize) {
  // Objetivo: manter progresso mais granular (>= 3 partes), sem forçar chunks grandes
  // para arquivos pequenos.
  if (file.size <= 0) return chunkSize;

  if (file.size < chunkSize * MIN_CHUNKS) {
    let size = Math.ceil(file.size / MIN_CHUNKS);

    // Para arquivos "grandes o suficiente", aplicamos um piso (evita chunks minúsculos).
    // Para arquivos muito pequenos, permitir chunks menores que MIN_CHUNK_SIZE é a única
    // forma de chegar perto de 3 partes sem criar chunks vazios.
    if (file.size >= MIN_CHUNK_SIZE * MIN_CHUNKS) {
      size = Math.max(size, MIN_CHUNK_SIZE);
    } else {
      size = Math.max(size, 1);
    }

    return size;
  }

  return chunkSize;
}

/**
 * Divide um arquivo em chunks.
 * Tenta produzir pelo menos 3 partes (para arquivos >= 3 bytes).
 * Para arquivos extremamente pequenos, retorna o máximo possível sem chunks vazios.
 *
 * @param {File} file - Arquivo a ser dividido
 * @param {number} [chunkSize] - Tamanho alvo de cada chunk (padrão: 5MB)
 * @returns {Array<Blob>} Array de chunks em ordem
 */
export function createChunks(file, chunkSize = DEFAULT_CHUNK_SIZE) {
  assertFile(file);

  const effectiveChunkSize = effectiveChunkSizeFor(file, chunkSize);

  const chunks = [];
  let start = 0;

  while (start < file.size) {
    const end = Math.min(start + effectiveChunkSize, file.size);
    const chunk = file.slice(start, end, file.type);
    chunks.push(chunk);
    start = end;
  }

  return chunks;
}

/**
 * Calcula número total de chunks usando a mesma lógica de createChunks().
 *
 * @param {File} file - Arquivo
 * @param {number} [chunkSize] - Tamanho alvo de cada chunk (padrão: 5MB)
 * @returns {number} Número de chunks
 */
export function calculateTotalChunks(file, chunkSize = DEFAULT_CHUNK_SIZE) {
  assertFile(file);

  const effectiveChunkSize = effectiveChunkSizeFor(file, chunkSize);
  if (file.size <= 0) return 0;

  return Math.ceil(file.size / effectiveChunkSize);
}
