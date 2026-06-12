// frontend/js/core/dom.js

/** Pega referências principais da UI do chat */
export const getElements = () => {
  return {
    textarea: document.getElementById('user-input'),
    chatForm: document.getElementById('chat-form'),
    chatFeed: document.getElementById('chat-feed'),
    fileInput: document.getElementById('file-input'),
    filePreview: document.getElementById('file-preview'),
    title: document.getElementById('main-title'),
    submitButton: document.querySelector('#chat-form button[type="submit"]'),
  };
};

/** Cria um elemento e aplica atributos/propriedades de forma segura */
export const createElement = (tag, attributes = {}) => {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(attributes)) {
    if (key in el) {
      try { el[key] = value; } catch { el.setAttribute(key, value); }
    } else {
      el.setAttribute(key, value);
    }
  }
  return el;
};

/** Dá foco inicial ao campo de escrita quando a UI carrega */
export const initUI = (textarea) => {
  textarea?.focus();
};

/**
 * Foco delegado:
 * Ao clicar em qualquer parte da .input-area que não seja botão/input, foca o textarea.
 * Registrado com segurança (só após o DOM estar pronto e se o nó existir).
 */
(function attachInputAreaFocusDelegation() {
  const attach = () => {
    const inputArea = document.querySelector('.input-area');
    if (!inputArea) return;

    inputArea.addEventListener('click', (e) => {
      const target = /** @type {Element} */ (e.target);
      const isControl = target.closest('textarea, button, label, input[type="file"]');
      if (!isControl) {
        inputArea.querySelector('textarea')?.focus();
      }
    });
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', attach, { once: true });
  } else {
    attach();
  }
})();
