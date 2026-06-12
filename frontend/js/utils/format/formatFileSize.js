/**
 * Formata bytes para unidade legível (B, KB, MB, GB)
 * @param {number} bytes - Tamanho em bytes
 * @returns {string} Tamanho formatado (ex: "14.5 KB", "2.3 MB")
 */
export function formatBytes(bytes) {
  if (!bytes || bytes <= 0) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB'];
  const k = 1024;
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  const value = (bytes / Math.pow(k, i)).toFixed(i === 0 ? 0 : 1);
  return `${value} ${units[i] || 'B'}`;
}
