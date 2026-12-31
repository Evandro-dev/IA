import { z } from 'zod';
import { EventSourceParserStream } from 'eventsource-parser/stream';
import { base, headers, errorMessage } from './http';
import { details, ready } from './contracts/chat';

const deltaEvent = z.object({ text: z.string() });
const activityEvent = z.object({ type: z.string() });

function parseEvent(value: string): unknown {
  try {
    return JSON.parse(value);
  } catch {
    throw new Error('O servidor enviou uma resposta incompleta. Confira o histórico da conversa.');
  }
}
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
  let opened = false;
  let terminal: z.infer<typeof details> | undefined;
  for await (const event of events) {
    const data = parseEvent(event.data);
    if (
      terminal ||
      (opened && event.event === 'ready') ||
      (!opened && ['delta', 'activity', 'recovery', 'completed'].includes(event.event ?? ''))
    ) {
      throw new Error('Sequência inválida de eventos. Confira o histórico da conversa.');
    }
    switch (event.event) {
      case 'ready': {
        const info = ready.parse(data);
        opened = true;
        started?.(info);
        break;
      }
      case 'delta':
        delta(deltaEvent.parse(data).text);
        break;
      case 'activity':
        activity(activityEvent.parse(data).type);
        break;
      case 'recovery':
        activity(errorMessage(data));
        break;
      case 'error':
        throw new Error(errorMessage(data));
      case 'completed':
        terminal = details.parse(data);
        break;
    }
  }
  if (terminal) return terminal;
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
    mode: 'same-origin',
    redirect: 'error',
    headers: { ...headers(csrf), 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
    signal,
  });
  if (response.status === 401) window.dispatchEvent(new Event('ia-session-check'));
  if (!response.ok) throw new Error(errorMessage(await response.json().catch(() => null)));
  if (
    !response.body ||
    response.headers.get('content-type')?.split(';')[0]?.trim().toLowerCase() !==
      'text/event-stream'
  )
    throw new Error('Fluxo indisponível.');
  return consume(response.body, delta, activity, started);
}
