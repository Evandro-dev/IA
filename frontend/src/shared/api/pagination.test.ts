import { expect, it } from 'vitest';
import { appendPage } from './pagination';

it('preserva a página anterior e remove repetições dentro e entre páginas', () => {
  const first = [{ id: 'a' }, { id: 'b' }];
  expect(appendPage(first, [{ id: 'b' }, { id: 'c' }, { id: 'c' }, { id: 'd' }])).toEqual([
    ...first,
    { id: 'c' },
    { id: 'd' },
  ]);
  expect(first).toHaveLength(2);
});
