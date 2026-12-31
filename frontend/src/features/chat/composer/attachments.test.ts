import { describe, expect, it } from 'vitest';
import { attachmentError } from './attachments';

describe('validação local de anexos', () => {
  it('conta os anexos novos e os da biblioteca no mesmo limite', () => {
    const file = new File(['teste'], 'nota.txt');
    expect(
      attachmentError(
        [file],
        Array.from({ length: 9 }, () => file),
        1,
      ),
    ).toBe('');
    expect(
      attachmentError(
        [file],
        Array.from({ length: 10 }, () => file),
        1,
      ),
    ).toContain('10 arquivos');
  });
  it('usa o limite de tamanho informado pela instalação', () => {
    const chunk = new File([new Uint8Array(512 * 1024)], 'pasta.txt');
    expect(attachmentError([chunk, chunk], [], 1)).toBe('');
    expect(attachmentError([chunk, chunk, chunk], [], 1)).toContain('1 MiB');
  });
  it('soma anexos da biblioteca antes de enviar e recusa tamanho inválido', () => {
    const old = { name: 'arquivo.pdf', size: 1024 ** 2 - 1 };
    expect(attachmentError([new File(['a'], 'a.txt')], [old], 1)).toBe('');
    expect(attachmentError([new File(['ab'], 'a.txt')], [old], 1)).toContain('1 MiB');
    expect(attachmentError([], [{ ...old, size: NaN }], 1)).toContain('tamanho');
  });
  it('aplica o limite de documentos por arquivo e na soma, sem contar imagens', () => {
    const pdf = { name: 'a.pdf', size: 25_000_000 };
    const large = { ...pdf, size: 50_000_000 };
    const image = { name: 'a.png', mime: 'image/png', size: 100 };
    expect(attachmentError([], [large], 64)).toBe('');
    expect(attachmentError([], [large], 64, 50_000_000)).toContain('50 MB');
    expect(attachmentError([], [pdf, pdf, image], 64, 50_000_000)).toBe('');
    expect(attachmentError([new File(['a'], 'a.txt')], [pdf, pdf], 64, 50_000_000)).toContain(
      '50 MB',
    );
  });
  it.each(['.env', '.env.local', 'dados.ENV', '.oculto'])('mantém %s fora do envio', (name) => {
    expect(attachmentError([new File(['texto'], name)], [], 64)).toContain('ocultos');
  });
});
