export interface ComposerState {
  text: string;
  isSubmitting: boolean;
  selectedMode: 'auto' | 'thinking' | 'fast';
}

export interface ComposerInput {
  text: string;
  hasText: boolean;
}
