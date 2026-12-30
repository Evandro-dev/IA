const SAFE_PROTOCOLS = new Set(['http:', 'https:', 'mailto:', 'tel:', 'blob:', 'data:']);
const SAFE_DATA_IMAGE_PATTERN = /^data:image\/(?:png|gif|jpeg|jpg|webp);base64,/i;

export function isSafeUrl(value: string, base = window.location.href): boolean {
  const raw = value.trim();
  if (!raw) return false;

  try {
    const url = new URL(raw, base);
    if (!SAFE_PROTOCOLS.has(url.protocol)) return false;
    if (url.protocol === 'data:') return SAFE_DATA_IMAGE_PATTERN.test(raw);
    return true;
  } catch {
    return false;
  }
}

export function toSafeUrl(value: string, fallback = '#', base = window.location.href): string {
  return isSafeUrl(value, base) ? value : fallback;
}

/** Only absolute web links are allowed in model output. */
export function webUrl(value?: string | null) {
  try {
    if (!value || !/^https?:\/\//i.test(value) || /[\r\n\t\\]/.test(value)) return;
    const url = new URL(value);
    if (['https:', 'http:'].includes(url.protocol) && !url.username && !url.password)
      return url.href;
  } catch {
    return;
  }
}
