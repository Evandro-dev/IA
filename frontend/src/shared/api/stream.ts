import { z } from 'zod';
import { EventSourceParserStream } from 'eventsource-parser/stream';
import { base, headers, errorMessage } from './http';
import { details, ready } from './contracts/chat';
export async function consume(
  body: ReadableStream<Uint8Array<ArrayBuffer>>,
  delta: (text: string) => void,
  activity: (label: string) => void,
  started?: (value: z.infer<typeof ready>) => void,
) {
  const events = body
    .pipeThrough(new TextDecoderStream())
    .pipeThrough(
      new EventSourceParserStream({ onError: 'terminate', maxBufferSize: 4 * 1024 * 1024 }),
    );
  for await (const event of events) {
    const data: unknown = JSON.parse(event.data);
    switch (event.event) {
      case 'ready':
        started?.(ready.parse(data));
        break;
      case 'delta':
        delta(z.object({ text: z.string() }).parse(data).text);
        break;
      case 'activity':
        activity(z.object({ type: z.string() }).parse(data).type);
        break;
      case 'recovery':
        activity(errorMessage(data));
        break;
      case 'error':
        throw new Error(errorMessage(data));
      case 'completed':
        return details.parse(data);
    }
  }
  throw new Error('O fluxo terminou antes da confirmação.');
}
export async function stream(
  id: string | undefined,
  csrf: string,
  data: unknown,
  signal: AbortSignal,
  delta: (text: string) => void,
  activity: (label: string) => void,
  started?: (value: z.infer<typeof ready>) => void,
) {
  const response = await fetch(base + '/conversations/' + (id ? id + '/' : '') + 'responses', {
    method: 'POST',
    headers: { ...headers(csrf), 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
    signal,
  });
  if (response.status === 401) window.dispatchEvent(new Event('ia-session-check'));
  if (!response.ok) throw new Error(errorMessage(await response.json()));
  if (!response.body) throw new Error('Fluxo indisponível.');
  return consume(response.body, delta, activity, started);
}
