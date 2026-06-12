// frontend/js/modules/chat/ui/utils/domUtils.js

import { createElement } from '../../../../core/dom.js';
import { upgradeAllPre } from '../../components/CodeBlock/CodeBlock.js';

export function appendPlainWithInlineCode(wrapper, raw) {
  const parts = String(raw ?? '').split(/(`[^`]*`)/g);

  for (const part of parts) {
    if (part.startsWith('`') && part.endsWith('`') && part.length >= 2) {
      const code = part.slice(1, -1);
      const codeEl = document.createElement('code');
      codeEl.textContent = code;
      wrapper.appendChild(codeEl);
    } else {
      const segments = part.split(/\r?\n/);
      segments.forEach((seg, i) => {
        wrapper.appendChild(document.createTextNode(seg));
        if (i < segments.length - 1) {
          wrapper.appendChild(document.createElement('br'));
        }
      });
    }
  }
}

export function postprocessAssistantHtml(container, row) {
  container.querySelectorAll('table').forEach(t => {
    t.classList.add('tabela-chat');
  });

  container.querySelectorAll('img').forEach(imgEl => {
    imgEl.classList.add('botao-icone');
    imgEl.setAttribute('loading', imgEl.getAttribute('loading') || 'lazy');
    imgEl.setAttribute('data-open-image-viewer', 'self');
    imgEl.tabIndex = 0;
    imgEl.setAttribute('role', 'button');
  });

  upgradeAllPre(container);
}

export { createElement };

