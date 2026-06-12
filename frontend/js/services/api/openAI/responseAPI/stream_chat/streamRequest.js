function sanitizeAllowedTools(value) {
  if (Array.isArray(value)) {
    const filtered = value
      .map((item) => String(item || '').trim())
      .filter((item) => item && item !== 'container');

    return filtered.length ? filtered.join(',') : '';
  }

  if (typeof value === 'string') {
    return value
      .split(',')
      .map((item) => item.trim())
      .filter((item) => item && item !== 'container')
      .join(',');
  }

  return '';
}

export function sanitizeStreamExtras(extras = {}) {
  const nextExtras = extras && typeof extras === 'object'
    ? { ...extras }
    : {};

  if (!Object.prototype.hasOwnProperty.call(nextExtras, 'ci')) {
    nextExtras.ci = true;
  }

  if (!Object.prototype.hasOwnProperty.call(nextExtras, 'allowed_tools')) {
    return nextExtras;
  }

  const allowedTools = sanitizeAllowedTools(nextExtras.allowed_tools);
  if (allowedTools) {
    nextExtras.allowed_tools = allowedTools;
    return nextExtras;
  }

  delete nextExtras.allowed_tools;
  return nextExtras;
}

export function buildStreamUrl({
  input,
  file_ids = [],
  extras = {},
  previous_response_id,
  conversation_id,
} = {}) {
  const prevId = String(previous_response_id || '').trim();
  const convId = String(conversation_id || '').trim();

  if (prevId && convId) {
    throw new Error('Envie apenas previous_response_id ou conversation_id por vez.');
  }

  const normalizedExtras = sanitizeStreamExtras(extras);
  const params = new URLSearchParams();

  if (typeof input === 'string' && input.trim()) {
    params.set('input', input.trim());
  }

  if (Array.isArray(file_ids) && file_ids.length) {
    params.set('file_ids', file_ids.join(','));
  }

  if (prevId) {
    params.set('previous_response_id', prevId);
  }

  if (convId) {
    params.set('conversation_id', convId);
  }

  for (const [key, value] of Object.entries(normalizedExtras)) {
    if (value !== undefined && value !== null) {
      params.set(key, String(value));
    }
  }

  const query = params.toString();
  return query ? `/api/ai/stream?${query}` : '/api/ai/stream';
}
