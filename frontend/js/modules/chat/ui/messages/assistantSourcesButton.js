import { createElement } from '../utils/domUtils.js';
import { cleanText, getHostLabel, normalizeUrl } from './assistantSourcesModel.js';

function getFaviconUrl(rawUrl) {
  try {
    const url = new URL(rawUrl, window.location.href);
    return `${url.origin}/favicon.ico`;
  } catch {
    return '';
  }
}

function createFavicon(rawUrl, className) {
  const src = getFaviconUrl(rawUrl);
  if (!src) return null;

  const img = document.createElement('img');
  img.className = className;
  img.src = src;
  img.alt = '';
  img.loading = 'lazy';
  img.decoding = 'async';
  img.referrerPolicy = 'no-referrer';
  img.addEventListener('error', () => {
    img.remove();
  }, { once: true });

  return img;
}

export function createPanelIcon() {
  return `
    <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <path d="M3 4h10M3 8h10M3 12h7" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>
    </svg>
  `;
}

export function ensureMetaHost(row) {
  if (row?.__assistantMeta instanceof HTMLElement) return row.__assistantMeta;

  const message = row?.querySelector?.('.text-message');
  if (!message) return null;

  const meta = createElement('div', {
    className: 'assistant-meta',
    hidden: true,
  });

  const actionsRow = row.querySelector('.turn-actions-row');
  if (actionsRow && actionsRow.parentNode === message) {
    message.insertBefore(meta, actionsRow);
  } else {
    message.appendChild(meta);
  }

  row.__assistantMeta = meta;
  return meta;
}

function ensureActionsHost(row) {
  if (row?.__assistantActions instanceof HTMLElement) return row.__assistantActions;
  return row?.querySelector?.('.turn-actions') || null;
}

export function ensureSourcesButton(row) {
  if (row?.__assistantSourcesButton instanceof HTMLElement) return row.__assistantSourcesButton;

  const actionsHost = ensureActionsHost(row);
  if (!actionsHost) return null;

  const button = createElement('button', {
    className: 'turn-action turn-action--label turn-action--sources',
    type: 'button',
  });

  actionsHost.appendChild(button);
  row.__assistantSourcesButton = button;
  return button;
}

function getSourceOriginKey(source = {}) {
  const url = cleanText(source.url || source.normalizedUrl);
  if (!url) return '';

  try {
    const parsed = new URL(url, window.location.href);
    return parsed.origin;
  } catch {
    return normalizeUrl(url);
  }
}

function collectSourcesButtonFavicons(sources = [], limit = 2) {
  const seen = new Set();
  const collected = [];

  for (const source of sources) {
    if (!source?.url) continue;
    const key = getSourceOriginKey(source);
    if (!key || seen.has(key)) continue;
    seen.add(key);
    collected.push(source);
    if (collected.length >= limit) break;
  }

  return collected;
}

function createSourcesButtonFavicon(source = {}) {
  const url = cleanText(source.url || source.normalizedUrl);
  if (!url) return null;

  const wrap = document.createElement('span');
  wrap.className = 'turn-action-source-favicon-wrap';

  const fallback = document.createElement('span');
  fallback.className = 'turn-action-source-favicon-fallback';
  fallback.textContent = cleanText(source.label || source.title || getHostLabel(url)).slice(0, 1).toUpperCase() || 'F';
  wrap.appendChild(fallback);

  const icon = createFavicon(url, 'turn-action-source-favicon');
  if (icon) {
    icon.addEventListener('load', () => {
      fallback.hidden = true;
    }, { once: true });
    wrap.prepend(icon);
  }

  return wrap;
}

export function setSourcesButtonContent(button, sources = []) {
  if (!(button instanceof HTMLElement)) return;

  const icons = collectSourcesButtonFavicons(sources, 2);
  const fragment = document.createDocumentFragment();

  if (icons.length) {
    const iconsWrap = document.createElement('span');
    iconsWrap.className = 'turn-action-sources__favicons';
    for (const source of icons) {
      const iconNode = createSourcesButtonFavicon(source);
      if (iconNode) iconsWrap.appendChild(iconNode);
    }
    if (iconsWrap.childNodes.length) {
      fragment.appendChild(iconsWrap);
    }
  }

  const label = document.createElement('span');
  label.className = 'turn-action-sources__label';
  label.textContent = 'Fontes';
  fragment.appendChild(label);

  button.replaceChildren(fragment);
}
