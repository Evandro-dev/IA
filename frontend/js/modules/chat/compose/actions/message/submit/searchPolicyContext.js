function normalizeText(value) {
  return String(value || '')
    .replace(/\s+/g, ' ')
    .trim();
}

function getRowRole(row) {
  const sender = String(
    row?.getAttribute?.('data-sender')
      || row?.getAttribute?.('data-message-author-role')
      || row?.querySelector?.('[data-message-author-role]')?.getAttribute?.('data-message-author-role')
      || '',
  ).trim().toLowerCase();

  return sender === 'assistant' ? 'assistant' : 'user';
}

function getRowText(row) {
  const content = row?.querySelector?.('.message-content') || row;
  return normalizeText(content?.textContent || '');
}

export function buildSearchPolicyContext(chatFeed, {
  maxMessages = 8,
  maxChars = 1000,
} = {}) {
  if (!chatFeed?.querySelectorAll) return '';

  const rows = Array.from(chatFeed.querySelectorAll('.chat-message'));
  const items = rows
    .map((row) => ({
      role: getRowRole(row),
      text: getRowText(row),
    }))
    .filter((item) => item.text);

  const recent = items.slice(-Math.max(1, maxMessages));
  const lines = recent.map((item) => `${item.role}: ${item.text}`);

  while (lines.length && lines.join('\n').length > maxChars) {
    lines.shift();
  }

  return lines.join('\n');
}

export default buildSearchPolicyContext;
