// frontend/js/modules/chat/ui/ChatUI.js

import {
  createAssistantMessage, createUserMessage, createLoadingDots, createElement
} from './index.js';

export const appendMessage = (chatFeed, sender, content, type = 'text') => {
  if (sender === 'assistant') {
    return createAssistantMessage(chatFeed, content, type);
  } else {
    return createUserMessage(chatFeed, content, type);
  }
};

export const showLoadingMessage = (chatFeed) =>
  appendMessage(chatFeed, 'assistant', createLoadingDots());

export const showErrorMessage = (chatFeed, message) => {
  const wrapper = createElement('div', { className: 'error-message' });
  const icon = createElement('i', { className: 'fas fa-exclamation-triangle', 'aria-hidden': 'true' });
  const text = createElement('span', { innerText: message || 'Ocorreu um erro inesperado' });
  wrapper.append(icon, text);
  return appendMessage(chatFeed, 'assistant', wrapper);
};
