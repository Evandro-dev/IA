import { beforeEach, describe, expect, it } from 'vitest';
import {
  clearComposerText,
  getComposerInput,
  getComposerState,
  setComposerMode,
  setComposerSubmitting,
  setComposerText,
} from './composerStore';

describe('composerStore', () => {
  beforeEach(() => {
    clearComposerText();
    setComposerSubmitting(false);
    setComposerMode('auto');
  });

  it('tracks text and trims submit input', () => {
    setComposerText('  hello  ');
    expect(getComposerState().text).toBe('  hello  ');
    expect(getComposerInput()).toEqual({ text: 'hello', hasText: true });
  });

  it('tracks selected mode', () => {
    setComposerMode('thinking');
    expect(getComposerState().selectedMode).toBe('thinking');
  });
});
