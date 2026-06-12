// frontend/js/ui/utils/media/normalizeImageSrc.js

/**
 * Normaliza fontes de imagem para uso no DOM.
 *
 * Aceita:
 * - URL normal: https://..., /path, blob:...
 * - Data URL: data:image/*;base64,...
 * - Base64 "crua" (somente o payload) -> vira data URL com MIME correto (se fornecido)
 *
 * Observações:
 * - NÃO tenta “adivinhar” com certeza o MIME. Se vier base64 cru e não houver mimeHint,
 *   usa "image/png" como fallback.
 *
 * @param {string} imgSrc
 * @param {object} [opts]
 * @param {string} [opts.mimeHint] Ex.: "image/jpeg", "image/png", "image/webp"
 * @returns {string}
 */
export function normalizeImageSrc(imgSrc, { mimeHint } = {}) {
  if (typeof imgSrc !== 'string') return imgSrc;
  const s = imgSrc.trim();
  if (!s) return s;

  // Já é data URL de imagem
  if (s.startsWith('data:image/')) return s;

  // blob: / http(s): / caminhos relativos: não mexe
  if (
    s.startsWith('blob:') ||
    s.startsWith('http://') ||
    s.startsWith('https://') ||
    s.startsWith('/') ||
    s.startsWith('./') ||
    s.startsWith('../')
  ) {
    return s;
  }

  // Se já for data: mas não é image (ou sem prefixo), não tenta “corrigir”
  if (s.startsWith('data:')) return s;

  // Heurística: parece base64 cru?
  // (não é prova, mas reduz risco de transformar string aleatória em data URL)
  const looksLikeBase64 =
    s.length >= 16 &&
    /^[A-Za-z0-9+/]+={0,2}$/.test(s) &&
    s.length % 4 === 0;

  if (!looksLikeBase64) return s;

  const mime =
    typeof mimeHint === 'string' && mimeHint.startsWith('image/')
      ? mimeHint
      : 'image/png';

  return `data:${mime};base64,${s}`;
}
