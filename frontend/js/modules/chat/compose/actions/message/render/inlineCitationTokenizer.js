function escapeMarkdownLabel(value) {
  return String(value || '').replace(/([\[\]\\])/g, '\\$1');
}

function normalizeCitationUrl(rawUrl) {
  const text = String(rawUrl || '').trim();
  if (!text) return '';
  if (/^https?:\/\//i.test(text)) return text;
  return `https://${text}`;
}

function citationLabelFromUrl(rawUrl) {
  return String(rawUrl || '')
    .trim()
    .replace(/^https?:\/\//i, '')
    .replace(/^www\./i, 'www.');
}

function buildCitationMarkdown(rawUrl) {
  const url = normalizeCitationUrl(rawUrl);
  if (!url) return '';

  const label = citationLabelFromUrl(rawUrl) || url;
  return `[${escapeMarkdownLabel(label)}](${url})`;
}

function matchNextCitation(text, startIndex = 0) {
  const source = String(text || '');
  const pattern = /\((https?:\/\/[^\s)]+|(?:www\.)?[\w.-]+\.[a-z]{2,}(?:\/[^\s)]*)?)\)/gi;
  pattern.lastIndex = startIndex;

  let match = pattern.exec(source);
  while (match) {
    const index = match.index || 0;
    const prevChar = index > 0 ? source[index - 1] : '';
    if (prevChar !== ']') {
      return {
        index,
        length: match[0].length,
        rawUrl: String(match[1] || '').trim(),
      };
    }
    match = pattern.exec(source);
  }

  return null;
}

export class InlineCitationTokenizer {
  constructor() {
    this.reset();
  }

  reset() {
    this.doneText = '';
    this.tailText = '';
  }

  feed(chunk) {
    this.tailText += String(chunk || '');
    this.#commitCompletedCitations();
    return this.getDisplayText();
  }

  flush() {
    this.#commitCompletedCitations();
    this.doneText += this.tailText;
    this.tailText = '';
    return this.getDisplayText();
  }

  getDisplayText() {
    return `${this.doneText}${this.tailText}`;
  }

  #commitCompletedCitations() {
    let cursor = 0;
    let nextTail = this.tailText;

    while (cursor < nextTail.length) {
      const match = matchNextCitation(nextTail, cursor);
      if (!match) break;

      const markdownCitation = buildCitationMarkdown(match.rawUrl);
      if (!markdownCitation) {
        cursor = match.index + match.length;
        continue;
      }

      this.doneText += nextTail.slice(0, match.index);
      this.doneText += markdownCitation;
      nextTail = nextTail.slice(match.index + match.length);
      cursor = 0;
    }

    this.tailText = nextTail;
  }
}
