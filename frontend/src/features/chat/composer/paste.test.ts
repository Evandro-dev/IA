import { it, expect } from 'vitest';
import { originals, pastedFile, textLimit } from './paste';
it('conserva código de uma linha e texto UTF-8 extenso', () => {
  for (const [raw, name] of [
    ['const mensagem = "' + 'ã'.repeat(80) + '";', 'trecho.js'],
    ['🚀'.repeat(textLimit), 'trecho.txt'],
  ] as const) {
    const f = pastedFile(raw, 0);
    expect(f?.name).toBe(name);
    if (f) expect(originals.get(f)).toBe(raw);
  }
});
it('não converte parágrafo comum, nem códigos curtos', () => {
  expect(pastedFile('Olá! '.repeat(40), 0)).toBeUndefined();
  expect(pastedFile('const x=1;', 0)).toBeUndefined();
  expect(
    pastedFile(
      'Entrega: revisar a documentação e enviar ao time quando estiver pronta.'.repeat(3),
      0,
    ),
  ).toBeUndefined();
});
