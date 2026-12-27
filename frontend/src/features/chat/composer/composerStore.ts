import { createMemoryStore } from '@shared/storage';
import type { ComposerInput, ComposerState } from './composerTypes';

const store = createMemoryStore<ComposerState>({
  text: '',
  isSubmitting: false,
  selectedMode: 'auto',
});

export function getComposerState(): Readonly<ComposerState> {
  return store.get();
}

export function setComposerText(text: string): void {
  store.patch({ text });
}

export function clearComposerText(): void {
  store.patch({ text: '' });
}

export function setComposerSubmitting(isSubmitting: boolean): void {
  store.patch({ isSubmitting });
}

export function setComposerMode(selectedMode: ComposerState['selectedMode']): void {
  store.patch({ selectedMode });
}

export function getComposerInput(): ComposerInput {
  const text = store.get().text.trim();
  return {
    text,
    hasText: text.length > 0,
  };
}

export const composerStore = store;
