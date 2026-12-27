import { expect, test } from 'vitest';
import { accessOptions, notice, proofResult } from './contracts';
test('modos da instalação e provas têm limites explícitos', () => {
  for (const registration_mode of ['closed', 'invite', 'public']) {
    expect(
      accessOptions.safeParse({
        registration_mode,
        providers: [],
        recovery_enabled: false,
        version: '1',
        documents: null,
      }).success,
    ).toBe(true);
  }
  expect(proofResult.safeParse({ next: 'signup', csrf: 'test' }).success).toBe(true);
  expect(proofResult.safeParse({ next: 'admin', csrf: 'test' }).success).toBe(false);
});
test('resposta pública não carrega existência nem destino', () => {
  expect(notice.safeParse({ message: 'Confira sua caixa.' }).success).toBe(true);
  expect(notice.safeParse({ message: 'ok', account_exists: true }).success).toBe(false);
  expect(notice.safeParse({ message: 'ok', email: 'x' }).success).toBe(false);
});
