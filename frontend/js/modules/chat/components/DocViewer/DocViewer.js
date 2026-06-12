// frontend/js/modules/chat/components/DocViewer/DocViewer.js

import { createElement } from '../../../../core/dom.js';

/* ===========================================================
   CONFIGURAÇÃO (edite aqui)
   -----------------------------------------------------------
   • ZOOM_DEFAULT:
       'page-width' | 'page-fit' | número (ex.: 90, 100, 110)
   • HIDE_TOOLBAR_DEFAULT:
       tenta esconder a UI do viewer (alguns navegadores ignoram)
   • ZOOM_MIN / ZOOM_MAX:
       limites ao usar número (em %)
   • PDF_UI_FLAGS:
       flags comuns aceitos por vários viewers embutidos
   =========================================================== */
export const DOCVIEWER_DEFAULTS = {
  ZOOM_DEFAULT: '100',   // ← mude para 90 / 100 / 110 se preferir
  HIDE_TOOLBAR_DEFAULT: false,
  ZOOM_MIN: 50,
  ZOOM_MAX: 300,
  PDF_UI_FLAGS: {
    toolbar: '0',
    navpanes: '0',
    statusbar: '0'
  }
};

/* Opcional: sobrescrever defaults em runtime */
export function setDocViewerDefaults(patch = {}) {
  if (patch == null || typeof patch !== 'object') return;
  if ('ZOOM_DEFAULT' in patch) DOCVIEWER_DEFAULTS.ZOOM_DEFAULT = patch.ZOOM_DEFAULT;
  if ('HIDE_TOOLBAR_DEFAULT' in patch) DOCVIEWER_DEFAULTS.HIDE_TOOLBAR_DEFAULT = !!patch.HIDE_TOOLBAR_DEFAULT;
  if ('ZOOM_MIN' in patch) DOCVIEWER_DEFAULTS.ZOOM_MIN = +patch.ZOOM_MIN || DOCVIEWER_DEFAULTS.ZOOM_MIN;
  if ('ZOOM_MAX' in patch) DOCVIEWER_DEFAULTS.ZOOM_MAX = +patch.ZOOM_MAX || DOCVIEWER_DEFAULTS.ZOOM_MAX;
  if ('PDF_UI_FLAGS' in patch && patch.PDF_UI_FLAGS && typeof patch.PDF_UI_FLAGS === 'object') {
    DOCVIEWER_DEFAULTS.PDF_UI_FLAGS = { ...DOCVIEWER_DEFAULTS.PDF_UI_FLAGS, ...patch.PDF_UI_FLAGS };
  }
}

/**
 * @param {Object} opts
 * @param {string} opts.src        Blob URL / data: / http(s):
 * @param {string} [opts.mime]
 * @param {string} [opts.name]
 * @param {'page-width'|'page-fit'|number|string} [opts.zoom]       // default vem de DOCVIEWER_DEFAULTS
 * @param {boolean} [opts.hideToolbar]                               // default vem de DOCVIEWER_DEFAULTS
 * @returns {HTMLElement}
 */
export function createDocViewer({
  src = '',
  mime = '',
  name = 'documento',
  zoom,                 // se omitido → DOCVIEWER_DEFAULTS.ZOOM_DEFAULT
  hideToolbar           // se omitido → DOCVIEWER_DEFAULTS.HIDE_TOOLBAR_DEFAULT
} = {}) {
  const root = createElement('div', { className: 'doc-viewer' });

  const type = (mime || '').toLowerCase();
  const isPdf  = type.includes('pdf') || /\.pdf(\?|#|$)/i.test(src);
  const isText = type.startsWith('text/') || /(json|xml|javascript|csv|markdown)/i.test(type) || /\.(txt|csv|log|md|json|xml|ya?ml|html|css|js|ts|py|java|sql)(\?|#|$)/i.test(src);
  const isImage = type.startsWith('image/') || /\.(png|jpe?g|gif|webp|bmp|svg)(\?|#|$)/i.test(src);

  if (isPdf) {
    const pdfSrc = buildPdfUrl(src, {
      zoom: zoom ?? DOCVIEWER_DEFAULTS.ZOOM_DEFAULT,
      hideToolbar: hideToolbar ?? DOCVIEWER_DEFAULTS.HIDE_TOOLBAR_DEFAULT
    });
    const iframe = createElement('iframe', {
      className: 'doc-frame',
      title: name,
      src: pdfSrc,
      allow: 'fullscreen'
    });
    root.appendChild(iframe);
    return root;
  }

  if (isImage) {
    const img = createElement('img', {
      className: 'doc-frame doc-frame--image',
      src,
      alt: name,
    });
    root.appendChild(img);
    return root;
  }

  if (isText) {
    const pre = createElement('pre', { className: 'doc-text' });
    fetch(src)
      .then(r => r.text())
      .then(t => { pre.textContent = t; })
      .catch(() => { pre.textContent = 'Não foi possível ler o conteúdo de texto.'; });
    root.appendChild(pre);
    return root;
  }

  const p = createElement('p', { className: 'doc-fallback' });
  p.innerHTML = `
    <b>Pré-visualização não suportada.</b><br/>
    Tipo: <code>${escapeHtml(type || 'desconhecido')}</code><br/>
    <a href="${src}" target="_blank" rel="noopener">Abrir / baixar</a>
  `;
  root.appendChild(p);
  return root;
}

/* ----------------------- helpers ----------------------- */

/** Monta a URL do PDF com zoom e (quando suportado) UI oculta. */
function buildPdfUrl(u, { zoom, hideToolbar } = {}) {
  let url = String(u || '');
  if (!url) return url;

  const zoomValue = normalizeZoom(zoom);
  url = setPdfParam(url, 'zoom', zoomValue);

  if (hideToolbar) {
    const flags = DOCVIEWER_DEFAULTS.PDF_UI_FLAGS || {};
    for (const [k, v] of Object.entries(flags)) {
      url = setPdfParam(url, k, v);
    }
  }
  return url;
}

function normalizeZoom(z) {
  if (z == null) return DOCVIEWER_DEFAULTS.ZOOM_DEFAULT;
  const v = String(z).trim().toLowerCase();
  if (v === 'page-width' || v === 'page-fit') return v;

  const num = Number(v.replace('%', ''));
  if (!Number.isNaN(num)) {
    const min = DOCVIEWER_DEFAULTS.ZOOM_MIN;
    const max = DOCVIEWER_DEFAULTS.ZOOM_MAX;
    const clamped = Math.max(min, Math.min(max, num));
    return String(clamped);
  }
  return DOCVIEWER_DEFAULTS.ZOOM_DEFAULT;
}

/** Adiciona ou substitui um parâmetro na hash (#) do URL do PDF. */
function setPdfParam(url, key, value) {
  const enc = encodeURIComponent(String(value));
  const re = new RegExp(`([#&])${key}=[^&]*`);
  if (re.test(url)) return url.replace(re, `$1${key}=${enc}`);
  return url + (url.includes('#') ? '&' : '#') + `${key}=${enc}`;
}

function escapeHtml(x) {
  return String(x).replace(/[&<>"']/g, (m) => ({
    '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'
  }[m]));
}
