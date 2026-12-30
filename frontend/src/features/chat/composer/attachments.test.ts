import { describe, expect, it } from 'vitest';
import { attachmentError } from './attachments';

describe('validação local de anexos', () => {
  it('conta os anexos novos e os da biblioteca no mesmo limite', () => {
    const file = new File(['teste'], 'nota.txt');
    expect(attachmentError([file], 9, 1)).toBe('');
    expect(attachmentError([file], 10, 1)).toContain('10 arquivos');
  });
  it('usa o limite de tamanho informado pela instalação', () => {
    const chunk = new File([new Uint8Array(512 * 1024)], 'pasta.txt');
    expect(attachmentError([chunk, chunk], 0, 1)).toBe('');
    expect(attachmentError([chunk, chunk, chunk], 0, 1)).toContain('1 MiB');
  });
  it.each(['.env', '.env.local', 'dados.ENV', '.oculto'])('mantém %s fora do envio', (name) => {
    expect(attachmentError([new File(['texto'], name)], 0, 64)).toContain('ocultos');
  });
});
