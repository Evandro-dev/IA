// markdownRenderer.js
import { upgradeAllPre } from '../modules/chat/components/CodeBlock/CodeBlock.js';

let md = null;
let renderTimeout = null;
let fullTextBuffer = '';
let contentElement = null;

function getDefaultRules(renderer) {
  return {
    table_open: renderer.renderer.rules.table_open || function (tokens, idx, options, env, self) {
      return self.renderToken(tokens, idx, options);
    },
    table_close: renderer.renderer.rules.table_close || function (tokens, idx, options, env, self) {
      return self.renderToken(tokens, idx, options);
    },
  };
}

function initMarkdown() {
  if (md) return md;

  try {
    const w = window;
    if (w.__mdIt && typeof w.__mdIt.render === 'function') {
      md = w.__mdIt;
    } else if (typeof w.markdownit === 'function') {
      w.__mdIt = w.markdownit({ html: false, linkify: true, breaks: false });
      md = w.__mdIt;
    } else {
      return null;
    }

    const defaultRules = getDefaultRules(md);
    md.renderer.rules.table_open = function (tokens, idx, options, env, self) {
      return '<div class="table-wrapper">' + defaultRules.table_open(tokens, idx, options, env, self);
    };
    md.renderer.rules.table_close = function (tokens, idx, options, env, self) {
      return defaultRules.table_close(tokens, idx, options, env, self) + '</div>';
    };
  } catch (_) {
    console.error('markdown-it nao disponivel');
  }

  return md;
}

function sanitizeHtml(html) {
  if (window.DOMPurify?.sanitize) {
    return window.DOMPurify.sanitize(html, {
      USE_PROFILES: { html: true },
      ADD_ATTR: ['target', 'rel', 'loading'],
    });
  }

  return html;
}

function renderMarkdownToContainer(markdown) {
  const renderer = initMarkdown();
  if (!renderer || typeof renderer.render !== 'function') {
    console.error('Renderizador markdown nao disponivel - nao e possivel exibir a resposta formatada.');
    return null;
  }

  try {
    const rawHtml = renderer.render(markdown);
    const safeHtml = sanitizeHtml(rawHtml);
    const temp = document.createElement('div');
    temp.innerHTML = safeHtml;
    upgradeAllPre(temp);
    return temp;
  } catch (err) {
    console.error('[Erro ao renderizar markdown]:', err);
    return null;
  }
}

export function renderMarkdown(markdown, targetElement, options = {}) {
  if (!targetElement) return;

  const temp = renderMarkdownToContainer(markdown);
  if (!temp) return;

  try {
    if (typeof options.postProcess === 'function') {
      options.postProcess(temp);
    }
    if (typeof options.beforeCommit === 'function') {
      options.beforeCommit(temp, targetElement);
    }
    targetElement.replaceChildren(...Array.from(temp.childNodes));
  } catch (err) {
    console.error('[Erro ao aplicar markdown no DOM]:', err);
  }
}

export function scheduleRender(markdown, targetElement, delay = 16, options = {}) {
  fullTextBuffer = markdown;
  contentElement = targetElement;
  if (renderTimeout) clearTimeout(renderTimeout);
  renderTimeout = setTimeout(() => {
    renderMarkdown(fullTextBuffer, contentElement, options);
    renderTimeout = null;
  }, delay);
}

export function flushRender(targetElement, options = {}) {
  if (renderTimeout) {
    clearTimeout(renderTimeout);
    renderTimeout = null;
  }
  renderMarkdown(fullTextBuffer, targetElement, options);
}

export function resetRenderer() {
  fullTextBuffer = '';
  if (renderTimeout) {
    clearTimeout(renderTimeout);
    renderTimeout = null;
  }
}
