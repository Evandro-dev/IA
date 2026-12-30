import { describe, it, expect } from 'vitest';
import { consume } from './stream';
function split(raw: string) {
  return new ReadableStream<Uint8Array<ArrayBuffer>>({
    start(c) {
      for (const byte of new TextEncoder().encode(raw)) c.enqueue(new Uint8Array([byte]));
      c.close();
    },
  });
}
describe('Streaming', () => {
  it('não revela o conteúdo de JSON inválido na mensagem de erro', async () => {
    await expect(
      consume(
        split('event: delta\ndata: texto-privado\n\n'),
        () => undefined,
        () => undefined,
      ),
    ).rejects.toThrow(
      /^O servidor enviou uma resposta incompleta\. Confira o histórico da conversa\.$/,
    );
  });
  it('preserva UTF-8 e eventos quebrados entre pacotes', async () => {
    let text = '';
    const end = await consume(
      split(
        ': ping\r\n\r\nevent: delta\r\ndata: {"text":"ação"}\r\n\r\nevent: completed\ndata: {"input":2}\n\n',
      ),
      (s) => {
        text += s;
      },
      () => undefined,
    );
    expect(text).toBe('ação');
    expect(end.input).toBe(2);
  });
  it('detecta um encerramento incompleto', async () => {
    await expect(
      consume(
        split(''),
        () => undefined,
        () => undefined,
      ),
    ).rejects.toThrow('confirmação');
  });
  it('propaga erro seguro', async () => {
    await expect(
      consume(
        split('event: error\ndata: {"message":"Saldo insuficiente"}\n\n'),
        () => undefined,
        () => undefined,
      ),
    ).rejects.toThrow('Saldo insuficiente');
  });
});
