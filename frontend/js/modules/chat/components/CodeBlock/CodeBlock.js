import { createElement } from '../../../../core/dom.js';
import {
  detectLanguage,
  stripPrologue,
  looksLikeHtmlCode,
  normalizeLanguage,
  displayLanguageName,
} from '../../lib/lang/detector.js';
import {
  COPY_ICON_SVG,
  copyTextToClipboard,
  setCopyButtonFeedback,
} from '../../ui/messages/base/MessageBubble.js';

const LANG_BADGE_ICON_SVG = `
<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" aria-hidden="true" viewBox="0 0 24 24" fill="none">
  <path d="M11 16L13 8" stroke="currentColor" stroke-width="2" stroke-linecap="round"></path>
  <path d="M17 15L19.6961 12.3039c.1678-.1678.1678-.44 0-.6078L17 9"
    stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"></path>
  <path d="M7 9L4.32151 11.6785c-.17757.1776-.17757.4654 0 .643L7 15"
    stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"></path>
</svg>
`;

const LOADING_ICON_SVG = `
<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" aria-hidden="true" viewBox="0 0 24 24" fill="none">
  <circle cx="12" cy="12" r="8" stroke="currentColor" stroke-width="2" opacity="0.28"></circle>
  <path d="M20 12a8 8 0 0 0-8-8" stroke="currentColor" stroke-width="2" stroke-linecap="round">
    <animateTransform
      attributeName="transform"
      attributeType="XML"
      type="rotate"
      from="0 12 12"
      to="360 12 12"
      dur="0.8s"
      repeatCount="indefinite"
    />
  </path>
</svg>
`;

function extractHintFromClasses(classStr) {
  const s = String(classStr || '');
  let m = s.match(/\blanguage-([a-z0-9_+\-.]+)\b/i);
  if (m?.[1]) return m[1];

  m = s.match(/\blang(?:uage)?-([a-z0-9_+\-.]+)\b/i);
  if (m?.[1]) return m[1];

  return '';
}

function extractLangHint(preEl, codeEl) {
  const direct =
    (codeEl && codeEl.getAttribute('data-lang')) ||
    (preEl && preEl.getAttribute('data-lang')) ||
    (preEl && preEl.getAttribute('data-language')) ||
    '';
  if (direct) return direct;

  const cls = [
    codeEl?.getAttribute?.('class') || '',
    preEl?.getAttribute?.('class') || '',
  ].join(' ');
  return extractHintFromClasses(cls);
}

export function setStreamingState(container, isStreaming = true) {
  const titleIcon = container?._titleIcon;
  const copyBtn = container?._copyBtn;

  if (!container || !titleIcon || !copyBtn) return container;

  if (isStreaming) {
    container.dataset.streaming = 'true';
    container.classList.add('is-streaming');
    titleIcon.innerHTML = LOADING_ICON_SVG.trim();
    copyBtn.disabled = true;
    copyBtn.setAttribute('aria-disabled', 'true');
    copyBtn.title = 'Gerando codigo...';
  } else {
    delete container.dataset.streaming;
    container.classList.remove('is-streaming');
    titleIcon.innerHTML = LANG_BADGE_ICON_SVG.trim();
    copyBtn.disabled = false;
    copyBtn.removeAttribute('aria-disabled');
    copyBtn.title = 'Copiar';
  }

  return container;
}

export function createCodeBlock({ code, lang = '', classes = [] } = {}) {
  const canon = normalizeLanguage(lang || '');

  const preShell = createElement('pre', {
    className: ['codeblock', 'code-block', ...classes].join(' ').trim(),
    role: 'group',
    'aria-label': canon ? `Bloco de codigo ${canon}` : 'Bloco de codigo',
  });

  const outer = createElement('div', { className: 'codeblock-outer' });
  const frame = createElement('div', { className: 'codeblock-frame' });

  const sticky = createElement('div', { className: 'codeblock-sticky' });
  const header = createElement('div', { className: 'codeblock-header' });

  const titleLeft = createElement('div', { className: 'codeblock-titleleft' });

  const titleIcon = createElement('span', { className: 'codeblock-titleicon' });
  titleIcon.innerHTML = LANG_BADGE_ICON_SVG.trim();

  const langTextEl = createElement('span', {
    className: 'codeblock-langtext',
    innerText: displayLanguageName(canon || 'txt'),
  });

  titleLeft.append(titleIcon, langTextEl);

  const actions = createElement('div', { className: 'codeblock-actions' });

  const copyBtn = createElement('button', {
    className: 'codeblock-copy',
    type: 'button',
    'aria-label': 'Copiar',
    title: 'Copiar',
  });
  copyBtn.innerHTML = COPY_ICON_SVG.trim();

  actions.append(copyBtn);
  header.append(titleLeft, actions);
  sticky.append(header);

  const body = createElement('div', { className: 'codeblock-body' });
  const bodyRow = createElement('div', { className: 'codeblock-bodyrow' });

  const innerPre = createElement('pre', { className: 'codeblock-pre' });
  const codeEl = createElement('code', { className: 'codeblock-code' });

  if (canon) {
    codeEl.setAttribute('data-lang', canon);
    codeEl.classList.add(`language-${canon}`);
    innerPre.classList.add(`language-${canon}`);
  }

  codeEl.textContent = String(code ?? '');
  innerPre.appendChild(codeEl);
  bodyRow.appendChild(innerPre);
  body.appendChild(bodyRow);

  frame.append(sticky, body);
  outer.appendChild(frame);
  preShell.appendChild(outer);

  copyBtn.addEventListener('click', async () => {
    if (copyBtn.disabled || preShell.dataset.streaming === 'true') return;

    const ok = await copyTextToClipboard(codeEl.textContent ?? '');
    setCopyButtonFeedback(copyBtn, ok, {
      defaultTitle: 'Copiar',
      successTitle: 'Copiado!',
      errorTitle: 'Nao foi possivel copiar',
      resetDelay: 1200,
    });
  });

  preShell._codeEl = codeEl;
  preShell._preEl = innerPre;
  preShell._langTextEl = langTextEl;
  preShell._titleIcon = titleIcon;
  preShell._copyBtn = copyBtn;

  preShell.setLanguage = (newLang) => setLanguage(preShell, newLang);
  preShell.setCodeText = (text) => setCodeText(preShell, text);
  preShell.appendCodeDelta = (delta) => appendCodeDelta(preShell, delta);
  preShell.setStreaming = (isStreaming) => setStreamingState(preShell, isStreaming);

  return preShell;
}

export function setLanguage(container, lang) {
  const codeEl = container?._codeEl;
  const pre = container?._preEl;
  const textEl = container?._langTextEl;

  const canon = normalizeLanguage(lang || '');
  if (!codeEl || !pre || !textEl) return container;

  textEl.textContent = displayLanguageName(canon || 'txt');

  Array.from(codeEl.classList)
    .filter((c) => c.startsWith('language-'))
    .forEach((c) => codeEl.classList.remove(c));
  Array.from(pre.classList)
    .filter((c) => c.startsWith('language-'))
    .forEach((c) => pre.classList.remove(c));

  if (canon) {
    codeEl.setAttribute('data-lang', canon);
    codeEl.classList.add(`language-${canon}`);
    pre.classList.add(`language-${canon}`);
  } else {
    codeEl.removeAttribute('data-lang');
  }

  return container;
}

export function setCodeText(container, text) {
  const codeEl = container?._codeEl;
  if (!codeEl) return container;
  codeEl.textContent = String(text ?? '');
  return container;
}

export function appendCodeDelta(container, delta) {
  const codeEl = container?._codeEl;
  if (!codeEl) return container;
  codeEl.textContent += String(delta ?? '');
  return container;
}

export function upgradePreCode(preCode) {
  if (!preCode) return null;

  const codeEl = preCode.querySelector('code');
  const raw = codeEl ? codeEl.textContent : preCode.textContent || '';

  const hint = extractLangHint(preCode, codeEl);
  const lang = normalizeLanguage(detectLanguage(raw, hint));

  const block = createCodeBlock({ code: raw, lang });
  preCode.replaceWith(block);
  return block;
}

export function upgradeAllPre(containerEl) {
  containerEl?.querySelectorAll?.('pre').forEach((pre) => {
    if (pre.closest('pre.code-block, pre.codeblock')) return;
    upgradePreCode(pre);
  });
}

const FENCE_RE_GLOBAL = /(^|\n)(```|~~~)\s*([A-Za-z0-9_+\-.]*)[^\n]*\n([\s\S]*?)\n\2(?!`)/g;

export function parseFences(raw) {
  const text = String(raw ?? '').replace(/\r\n/g, '\n');
  const out = [];
  let m;
  while ((m = FENCE_RE_GLOBAL.exec(text)) !== null) {
    out.push({ lang: (m[3] || '').trim(), body: m[4] ?? '' });
  }
  return out;
}

export { looksLikeHtmlCode, stripPrologue, detectLanguage } from '../../lib/lang/detector.js';

export function buildCodeNodesFromRaw(raw) {
  const text = String(raw ?? '');
  const nodes = [];

  const blocks = parseFences(text);
  if (blocks.length) {
    for (const { lang: fenceLang, body } of blocks) {
      const lang = normalizeLanguage(detectLanguage(body, fenceLang));
      nodes.push(createCodeBlock({ code: body, lang }));
    }
    return nodes;
  }

  const probe = stripPrologue(text);
  if (looksLikeHtmlCode(probe)) {
    const lang = normalizeLanguage(detectLanguage(text, 'html'));
    nodes.push(createCodeBlock({ code: text, lang }));
    return nodes;
  }

  if (/\n/.test(probe) && /[{<>()=\[\]:;]/.test(probe)) {
    const lang = normalizeLanguage(detectLanguage(text));
    if (lang !== 'txt') {
      nodes.push(createCodeBlock({ code: text, lang }));
      return nodes;
    }
  }

  return null;
}
