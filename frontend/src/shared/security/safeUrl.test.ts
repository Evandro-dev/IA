import { describe, expect, it } from 'vitest';
import { isSafeUrl, toSafeUrl } from './safeUrl';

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
