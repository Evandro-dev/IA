import {
  cleanText,
  getHostLabel,
  isInternalCitationHref,
} from './assistantSourcesModel.js';

let floatingPreviewHost = null;
let floatingPreviewAnchor = null;

function positionFloatingPreview(anchor, previewNode) {
  if (!(anchor instanceof HTMLElement) || !(previewNode instanceof HTMLElement)) return;

  const anchorRect = anchor.getBoundingClientRect();
  const previewRect = previewNode.getBoundingClientRect();
  const viewportWidth = window.innerWidth || document.documentElement.clientWidth || 0;
  const viewportHeight = window.innerHeight || document.documentElement.clientHeight || 0;
  const margin = 12;
  const gap = 10;

  let left = anchorRect.left;
  if (left + previewRect.width > viewportWidth - margin) {
    left = viewportWidth - previewRect.width - margin;
  }
  if (left < margin) {
    left = margin;
  }

  const spaceBelow = viewportHeight - anchorRect.bottom;
  const spaceAbove = anchorRect.top;
  const shouldOpenAbove = spaceBelow < previewRect.height + gap && spaceAbove > spaceBelow;

  let top = shouldOpenAbove
    ? anchorRect.top - previewRect.height - gap
    : anchorRect.bottom + gap;

  if (top < margin) {
    top = margin;
  }
  if (top + previewRect.height > viewportHeight - margin) {
    top = Math.max(margin, viewportHeight - previewRect.height - margin);
  }

  previewNode.style.left = `${Math.round(left)}px`;
  previewNode.style.top = `${Math.round(top)}px`;
}

function buildFloatingPreviewContent(source) {
  const fragment = document.createDocumentFragment();

  const previewTitle = document.createElement('span');
  previewTitle.className = 'assistant-inline-citation__preview-title';
  previewTitle.textContent = cleanText(source.title) || cleanText(source.label) || getHostLabel(source.url);
  fragment.appendChild(previewTitle);

  const previewMeta = document.createElement('span');
  previewMeta.className = 'assistant-inline-citation__preview-meta';
  previewMeta.textContent = getHostLabel(source.url);
  fragment.appendChild(previewMeta);

  if (cleanText(source.snippet)) {
    const previewBody = document.createElement('span');
    previewBody.className = 'assistant-inline-citation__preview-snippet';
    previewBody.textContent = cleanText(source.snippet);
    fragment.appendChild(previewBody);
  }

  return fragment;
}

function ensureFloatingPreviewHost() {
  if (floatingPreviewHost instanceof HTMLElement) {
    return floatingPreviewHost;
  }

  const host = document.createElement('div');
  host.className = 'assistant-inline-citation__preview assistant-inline-citation__preview--floating';
  host.hidden = true;
  document.body.appendChild(host);

  const reposition = () => {
    if (!(floatingPreviewAnchor instanceof HTMLElement) || host.hidden) return;
    positionFloatingPreview(floatingPreviewAnchor, host);
  };

  window.addEventListener('resize', reposition);
  document.addEventListener('scroll', reposition, true);

  floatingPreviewHost = host;
  return host;
}

function clearFloatingPreview() {
  if (!(floatingPreviewHost instanceof HTMLElement)) return;
  floatingPreviewAnchor = null;
  floatingPreviewHost.hidden = true;
  floatingPreviewHost.replaceChildren();
  floatingPreviewHost.style.left = '';
  floatingPreviewHost.style.top = '';
}

export function getInlineCitationSource(anchor) {
  if (!(anchor instanceof HTMLElement)) return null;
  const source = anchor.__assistantCitationSource;
  return source && typeof source === 'object' ? source : null;
}

function refreshFloatingPreviewForAnchor(anchor) {
  if (floatingPreviewAnchor !== anchor) return;
  if (!(floatingPreviewHost instanceof HTMLElement) || floatingPreviewHost.hidden) return;

  const currentSource = getInlineCitationSource(anchor);
  if (!currentSource) {
    clearFloatingPreview();
    return;
  }

  floatingPreviewHost.replaceChildren(buildFloatingPreviewContent(currentSource));
  positionFloatingPreview(anchor, floatingPreviewHost);
}

export function syncInlineCitationSource(anchor, source) {
  if (!(anchor instanceof HTMLElement) || !source) return;

  anchor.__assistantCitationSource = source;
  anchor.dataset.sourceId = source.id;
  anchor.title = source.label || cleanText(anchor.title);
  anchor.setAttribute(
    'aria-label',
    source.label
      || cleanText(anchor.dataset.citationLabel)
      || cleanText(source.title)
      || cleanText(source.label),
  );

  const href = anchor.getAttribute('href') || anchor.href || '';
  if (source.url && (!href || isInternalCitationHref(href))) {
    anchor.setAttribute('href', source.url);
    anchor.target = '_blank';
    anchor.rel = 'noreferrer noopener';
  }

  refreshFloatingPreviewForAnchor(anchor);
}

export function bindInlineCitationPreview(anchor, source) {
  if (!(anchor instanceof HTMLElement) || !source) return;
  anchor.__assistantCitationSource = source;
  if (anchor.dataset.previewBound === 'true') {
    if (floatingPreviewAnchor === anchor && floatingPreviewHost instanceof HTMLElement && !floatingPreviewHost.hidden) {
      const currentSource = getInlineCitationSource(anchor);
      if (currentSource) {
        floatingPreviewHost.replaceChildren(buildFloatingPreviewContent(currentSource));
        positionFloatingPreview(anchor, floatingPreviewHost);
      }
    }
    return;
  }

  const showPreview = () => {
    const currentSource = getInlineCitationSource(anchor);
    if (!currentSource) return;
    const host = ensureFloatingPreviewHost();
    host.replaceChildren(buildFloatingPreviewContent(currentSource));
    host.hidden = false;
    floatingPreviewAnchor = anchor;
    positionFloatingPreview(anchor, host);
  };

  const hidePreview = () => {
    if (floatingPreviewAnchor !== anchor) return;
    clearFloatingPreview();
  };

  anchor.addEventListener('mouseenter', showPreview);
  anchor.addEventListener('focus', showPreview);
  anchor.addEventListener('mouseleave', hidePreview);
  anchor.addEventListener('blur', hidePreview);
  anchor.addEventListener('click', hidePreview);
  anchor.dataset.previewBound = 'true';
}
