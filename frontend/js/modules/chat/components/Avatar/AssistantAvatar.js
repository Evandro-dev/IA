import { createElement } from '../../../../core/dom.js';

export const createAssistantAvatar = () => createElement('div', {
  className: 'assistant-avatar',
  innerHTML: '🤖'
});
