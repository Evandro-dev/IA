import { describe, expect, it } from 'vitest';
import { isSafeUrl, toSafeUrl, webUrl } from './safeUrl';

describe('safeUrl', () => {
  it('accepts http and https URLs', () => {
    expect(isSafeUrl('https://example.com')).toBe(true);
    expect(isSafeUrl('http://example.com')).toBe(true);
  });

  it('rejects javascript URLs', () => {
    expect(isSafeUrl('javascript:alert(1)')).toBe(false);
    expect(toSafeUrl('javascript:alert(1)')).toBe('#');
  });

  it('accepts base64 image data URLs only', () => {
    expect(isSafeUrl('data:image/png;base64,abc')).toBe(true);
    expect(isSafeUrl('data:text/html;base64,abc')).toBe(false);
  });
});

describe('links em mensagens e fontes', () => {
  it('normaliza endereços web absolutos', () => {
    expect(webUrl('https://EXAMPLE.ORG/a b')).toBe('https://example.org/a%20b');
  });
  it.each([
    'javascript:alert(1)',
    'data:image/png;base64,abc',
    'blob:https://example.test/value',
    '//example.org',
    '/settings/account',
    'https://nome:senha@example.test/',
    'https://example.test/\nrecurso',
    'http:\\example.test/',
  ])('recusa %s', (value) => expect(webUrl(value)).toBeUndefined());
});
