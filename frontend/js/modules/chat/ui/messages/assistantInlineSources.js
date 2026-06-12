import {
  cleanText,
  getHostLabel,
  isInternalCitationHref,
  looksLikeUrlLabel,
  normalizeSource,
  normalizeUrl,
  sourceIdentity,
} from './assistantSourcesModel.js';
import {
  bindInlineCitationPreview,
  getInlineCitationSource,
  syncInlineCitationSource,
} from './assistantInlinePreview.js';

function matchSourceByHref(sources, href) {
  const normalizedHref = normalizeUrl(href);
  if (!normalizedHref) return null;

  return sources.find((source) => source.normalizedUrl === normalizedHref)
    || sources.find((source) => source.normalizedUrl && normalizedHref.startsWith(source.normalizedUrl))
    || sources.find((source) => source.normalizedUrl && source.normalizedUrl.startsWith(normalizedHref))
    || null;
}

function buildFallbackSource(anchor) {
  if (!(anchor instanceof HTMLAnchorElement)) return null;

  const href = cleanText(anchor.getAttribute('href') || anchor.href);
  if (!href) return null;
  if (isInternalCitationHref(href)) return null;

  const currentLabel = cleanText(anchor.dataset.citationLabel || anchor.textContent);
  const title = looksLikeUrlLabel(currentLabel) ? '' : currentLabel;

  return normalizeSource({
    type: 'url',
    url: href,
    title,
    label: currentLabel || getHostLabel(href),
    origins: ['inline'],
  });
}

function decorateInlineCitation(anchor, source) {
  if (!(anchor instanceof HTMLElement) || !source) return;

  const currentLabel = cleanText(anchor.dataset.citationLabel || anchor.textContent);
  const labelText = looksLikeUrlLabel(currentLabel)
    ? (cleanText(source.title) || cleanText(source.label) || getHostLabel(source.url))
    : (currentLabel || cleanText(source.title) || cleanText(source.label) || getHostLabel(source.url));

  anchor.classList.add('assistant-inline-citation');
  anchor.dataset.citationEnhanced = 'true';
  anchor.dataset.sourceId = source.id;
  anchor.dataset.citationLabel = labelText;
  syncInlineCitationSource(anchor, source);
  let icon = anchor.querySelector('.assistant-inline-citation__icon');
  let label = anchor.querySelector('.assistant-inline-citation__label');

  if (!icon && !label) {
    anchor.textContent = '';
  }

  if (!icon) {
    try {
      const url = new URL(source.url, window.location.href);
      const img = document.createElement('img');
      img.className = 'assistant-inline-citation__icon';
      img.src = `${url.origin}/favicon.ico`;
      img.alt = '';
      img.loading = 'lazy';
      img.decoding = 'async';
      img.referrerPolicy = 'no-referrer';
      img.addEventListener('error', () => {
        img.remove();
      }, { once: true });
      icon = img;
    } catch {
      icon = null;
    }
    if (icon) anchor.appendChild(icon);
  }

  if (!label) {
    label = document.createElement('span');
    label.className = 'assistant-inline-citation__label';
    anchor.appendChild(label);
  }
  label.textContent = labelText;

  bindInlineCitationPreview(anchor, source);
}

function trimEdgeChar(textNode, edge) {
  if (!(textNode instanceof Text)) return;
  const text = textNode.textContent || '';
  if (!text) return;

  if (edge === 'end' && text.endsWith('(')) {
    textNode.textContent = text.slice(0, -1);
    return;
  }

  if (edge === 'start' && text.startsWith(')')) {
    textNode.textContent = text.slice(1);
  }
}

function stripCitationParens(anchor) {
  if (!(anchor instanceof HTMLElement)) return;

  trimEdgeChar(anchor.previousSibling, 'end');
  trimEdgeChar(anchor.nextSibling, 'start');
}

function decorateInlineSourcesInContainer(content, sources, options = {}) {
  const allowFallback = options.allowFallback === true;
  if (!(content instanceof HTMLElement)) return 0;
  if (!sources.length && !allowFallback) return 0;
  const annotationCitations = Array.isArray(options.annotationCitations)
    ? options.annotationCitations
    : [];

  const rootAnchors = content.matches('a[href]')
    ? [content]
    : [];
  const nestedAnchors = [
    ...content.querySelectorAll(
      'a[href], .markdown-body a[href], .markdown-stream-segment a[href]',
    ),
  ];

  let decorated = 0;
  let annotationCursor = 0;
  const anchors = [...new Set([...rootAnchors, ...nestedAnchors])];
  for (const anchor of anchors) {
    const href = anchor.getAttribute('href') || anchor.href || '';
    let source = matchSourceByHref(sources, href);

    if (!source && isInternalCitationHref(href)) {
      source = annotationCitations[annotationCursor] || null;
      annotationCursor += 1;
    }

    if (!source && allowFallback) {
      source = buildFallbackSource(anchor);
    }

    if (!source) continue;

    if (source.url && isInternalCitationHref(href)) {
      anchor.setAttribute('href', source.url);
    }

    decorateInlineCitation(anchor, source);
    stripCitationParens(anchor);
    decorated += 1;
  }

  return decorated;
}

export function decorateInlineSources(row, sources, options = {}) {
  const allowFallback = options.allowFallback === true;
  const content = row?.__assistantContent || row?.querySelector?.('.message-content');
  return decorateInlineSourcesInContainer(content, sources, {
    allowFallback,
    annotationCitations: options.annotationCitations || [],
  });
}

export function decorateInlineSourcesInAssistantContainer(content, sources, options = {}) {
  return decorateInlineSourcesInContainer(content, sources, options);
}

export function refreshInlineSourcesInContainer(container, sources = [], annotationCitations = []) {
  if (!(container instanceof HTMLElement)) return 0;
  if (!sources.length && !annotationCitations.length) return 0;

  const anchors = [
    ...container.querySelectorAll('a.assistant-inline-citation[href], .markdown-body a.assistant-inline-citation[href], .markdown-stream-segment a.assistant-inline-citation[href]'),
  ];

  let refreshed = 0;
  let annotationCursor = 0;

  for (const anchor of anchors) {
    const href = anchor.getAttribute('href') || anchor.href || '';
    let source = matchSourceByHref(sources, href);

    if (!source) {
      const sourceId = cleanText(anchor.dataset.sourceId);
      if (sourceId) {
        source = sources.find((entry) => cleanText(entry.id) === sourceId) || null;
      }
    }

    if (!source && isInternalCitationHref(href)) {
      source = annotationCitations[annotationCursor] || null;
      annotationCursor += 1;
    }

    if (!source) continue;

    syncInlineCitationSource(anchor, source);
    refreshed += 1;
  }

  return refreshed;
}

function citationReuseKey(anchor) {
  if (!(anchor instanceof HTMLElement)) return '';
  const href = cleanText(anchor.getAttribute('href') || anchor.href);
  const sourceId = cleanText(anchor.dataset.sourceId);
  const label = cleanText(anchor.dataset.citationLabel || anchor.textContent);
  return [sourceId, normalizeUrl(href) || href, label].filter(Boolean).join('::');
}

export function preserveInlineCitationNodes(currentContainer, nextContainer) {
  if (!(currentContainer instanceof HTMLElement) || !(nextContainer instanceof HTMLElement)) return 0;

  const currentAnchors = [
    ...currentContainer.querySelectorAll('a.assistant-inline-citation[href]'),
  ];
  if (!currentAnchors.length) return 0;

  const byKey = new Map();
  for (const anchor of currentAnchors) {
    const key = citationReuseKey(anchor);
    if (!key || byKey.has(key)) continue;
    byKey.set(key, anchor);
  }

  let reused = 0;
  const nextAnchors = [
    ...nextContainer.querySelectorAll('a.assistant-inline-citation[href]'),
  ];

  for (const nextAnchor of nextAnchors) {
    const key = citationReuseKey(nextAnchor);
    if (!key) continue;

    const currentAnchor = byKey.get(key);
    if (!(currentAnchor instanceof HTMLElement)) continue;

    const nextSource = getInlineCitationSource(nextAnchor);
    if (nextSource) {
      syncInlineCitationSource(currentAnchor, nextSource);
    }

    const nextLabel = cleanText(nextAnchor.dataset.citationLabel || nextAnchor.textContent);
    if (nextLabel) {
      currentAnchor.dataset.citationLabel = nextLabel;
      const labelEl = currentAnchor.querySelector('.assistant-inline-citation__label');
      if (labelEl) {
        labelEl.textContent = nextLabel;
      }
    }

    nextAnchor.replaceWith(currentAnchor);
    reused += 1;
  }

  return reused;
}

export function collectInlineSourcesInContainer(container) {
  if (!(container instanceof HTMLElement)) return [];

  const seen = new Set();
  const collected = [];
  const anchors = [...container.querySelectorAll('a[href]')];

  for (const anchor of anchors) {
    const source = buildFallbackSource(anchor);
    if (!source?.label) continue;

    const key = sourceIdentity(source);
    if (!key || seen.has(key)) continue;

    seen.add(key);
    collected.push(source);
  }

  return collected;
}
