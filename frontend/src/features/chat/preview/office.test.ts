import { it, expect } from 'vitest';
import { zipSync, strToU8 } from 'fflate';
import { office } from './office';
function doc(name: string, value: string) {
  const bytes = zipSync({ [name]: strToU8(value) });
  return new Blob([new Uint8Array(bytes)]);
}
it('extrai texto local de documento e valores da planilha sem executar fórmulas', async () => {
  expect(
    await office(
      doc(
        'word/document.xml',
        '<w:document xmlns:w="test"><w:p><w:t>Memória</w:t></w:p></w:document>',
      ),
      true,
    ),
  ).toBe('Memória');
  expect(
    await office(
      doc(
        'xl/worksheets/sheet1.xml',
        '<sheet><row><c r="A1"><f>TEST()</f><v>14</v></c><c r="C1"><v>7</v></c></row></sheet>',
      ),
      false,
    ),
  ).toBe('14\t\t7');
});
it('recusa entidades externas e arquivos inesperados', async () => {
  await expect(office(doc('word/document.xml', '<!DOCTYPE a><a/>'), true)).rejects.toThrow();
  await expect(office(doc('../document.xml', '<p/>'), true)).rejects.toThrow();
});
