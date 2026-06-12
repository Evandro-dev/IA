import {
  renderMarkdown,
} from '../../../../../../utils/markdownRenderer.js';
import { createCodeBlock } from '../../../../components/CodeBlock/CodeBlock.js';
import { InlineCitationTokenizer } from './inlineCitationTokenizer.js';

export class MessageRenderer {
  constructor(contentElement, options = {}) {
    this.contentElement = contentElement;
    this.fullTextBuffer = '';
    this.blocks = new Map();
    this.afterTextRender = typeof options.afterTextRender === 'function'
      ? options.afterTextRender
      : null;
    this.beforeTextCommit = typeof options.beforeTextCommit === 'function'
      ? options.beforeTextCommit
      : null;
    this.textRenderTimer = null;
    this.inlineCitationTokenizer = new InlineCitationTokenizer();

    this.currentTextEl = null;
    this.currentTextBuffer = '';
    this.currentTextDisplayBuffer = '';
  }

  reset() {
    this._clearTextRenderTimer();
    this.fullTextBuffer = '';
    this.blocks.clear();
    this.inlineCitationTokenizer.reset();
    this.currentTextEl = null;
    this.currentTextBuffer = '';
    this.currentTextDisplayBuffer = '';

    if (this.contentElement) {
      this.contentElement.innerHTML = '';
    }
  }

  finalize() {
    if (!this.contentElement) return;
    this._clearTextRenderTimer();
    renderMarkdown(this.fullTextBuffer, this.contentElement, {
      postProcess: this.afterTextRender,
    });
    this.blocks.clear();
    this.inlineCitationTokenizer.reset();
    this.currentTextEl = null;
    this.currentTextBuffer = '';
    this.currentTextDisplayBuffer = '';
  }

  _clearTextRenderTimer() {
    if (!this.textRenderTimer) return;
    clearTimeout(this.textRenderTimer);
    this.textRenderTimer = null;
  }

  _ensureTextEl() {
    if (this.currentTextEl) return this.currentTextEl;

    const el = document.createElement('div');
    el.className = 'markdown-stream-segment';
    this.contentElement.appendChild(el);
    this.currentTextEl = el;
    return el;
  }

  _renderCurrentText() {
    if (!this.currentTextEl) return;
    this._clearTextRenderTimer();
    this.textRenderTimer = setTimeout(() => {
      this.textRenderTimer = null;
      if (!this.currentTextEl) return;
      renderMarkdown(this.currentTextDisplayBuffer || this.currentTextBuffer, this.currentTextEl, {
        postProcess: this.afterTextRender,
        beforeCommit: this.beforeTextCommit,
      });
    }, 72);
  }

  _flushCurrentText() {
    if (!this.currentTextEl) return;
    this._clearTextRenderTimer();
    renderMarkdown(this.currentTextDisplayBuffer || this.currentTextBuffer, this.currentTextEl, {
      postProcess: this.afterTextRender,
      beforeCommit: this.beforeTextCommit,
    });
  }

  _breakTextFlow() {
    this.inlineCitationTokenizer.reset();
    this.currentTextEl = null;
    this.currentTextBuffer = '';
    this.currentTextDisplayBuffer = '';
  }

  onTextDelta(payload) {
    const delta = String(payload?.delta || '');
    if (!delta) return;

    this.fullTextBuffer += delta;
    this.currentTextBuffer += delta;
    this.currentTextDisplayBuffer = this.inlineCitationTokenizer.feed(delta);

    this._ensureTextEl();
    this._renderCurrentText();
  }

  onTextDone() {
    if (!this.currentTextEl) return;
    this.currentTextDisplayBuffer = this.inlineCitationTokenizer.flush();
    this._flushCurrentText();
  }

  onBlockOpen(payload) {
    const { block_id, language } = payload || {};
    if (!block_id) return;

    this._flushCurrentText();
    this.fullTextBuffer += `\n\`\`\`${language || ''}\n`;
    this._breakTextFlow();

    const blockEl = createCodeBlock({
      code: '',
      lang: language || '',
      classes: ['is-streaming'],
    });

    blockEl.setStreaming?.(true);
    this.contentElement.appendChild(blockEl);

    this.blocks.set(block_id, {
      lang: language || '',
      buffer: '',
      el: blockEl,
    });
  }

  onBlockDelta(payload) {
    const { block_id, delta } = payload || {};
    if (!block_id || !delta) return;

    const block = this.blocks.get(block_id);
    if (!block) return;

    block.buffer += delta;
    block.el.appendCodeDelta?.(delta);
    this.fullTextBuffer += delta;
  }

  onBlockClose(payload) {
    const { block_id } = payload || {};
    if (!block_id) return;

    const block = this.blocks.get(block_id);
    if (!block) return;

    block.el.setStreaming?.(false);

    this.fullTextBuffer += '\n```\n';
    this.blocks.delete(block_id);
    this._breakTextFlow();
  }
}
