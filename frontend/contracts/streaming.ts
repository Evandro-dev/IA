import axios from 'axios';
import type { Message } from '../src/shared/api/contracts/chat';
import type { Session } from '../src/shared/api/contracts/identity';

const skip = () => {};
let receipt = '';
let lookup = '';
axios.defaults.adapter = async (config) => {
  lookup = config.url ?? '';
  if (!receipt || config.method !== 'get' || !lookup.startsWith('/runs/'))
    throw new Error('offline');
  return {
    config,
    headers: {},
    data: { id: receipt, state: 'running' },
    status: 200,
    statusText: 'OK',
  };
};

// Configure the adapter before the real HTTP module creates its instance.
const { consume } = await import('../src/shared/api/stream.ts');
const { submitTurn } = await import('../src/features/chat/submitTurn.ts');
const { setComposerText } = await import('../src/features/chat/composer/composerStore.ts');
globalThis.requestAnimationFrame = () => 1;
globalThis.cancelAnimationFrame = skip;

function fragmented(frames: string[]) {
  return new ReadableStream<Uint8Array<ArrayBuffer>>({
    start(controller) {
      for (const byte of new TextEncoder().encode(frames.join(''))) {
        controller.enqueue(new Uint8Array([byte]));
      }
      controller.close();
    },
  });
}

async function parse(frames: string[]) {
  let text = '';
  let activities = 0;
  let starts = 0;
  let completed = false;
  try {
    const details = await consume(
      fragmented(frames),
      (s) => {
        text += s;
      },
      () => activities++,
      () => starts++,
    );
    completed = details.output === 2;
  } catch {
    // Only pass structural observations to the parent.
  }
  return {
    starts,
    activities,
    completed,
    unicode: text === 'Ação 🌎',
    refusal: text === 'Recusa simulada',
  };
}

async function submit(frames: string[], session: Session, id: string, mode: string) {
  const request = { current: null as AbortController | null };
  let sent: unknown;
  let accepts = 0;
  let rows: Message[] = [];
  let recovered = false;
  let busy = false;
  let failed = false;
  lookup = '';
  receipt = mode === 'reconcile' ? id : '';
  globalThis.fetch = async (_, options) => {
    sent = JSON.parse(String(options?.body)) as unknown;
    if (mode === 'abort') {
      request.current?.abort();
      throw new DOMException('aborted', 'AbortError');
    }
    if (mode === 'reconcile') throw new Error('offline');
    return new Response(fragmented(frames), { headers: { 'Content-Type': 'text/event-stream' } });
  };
  setComposerText('Ação 🌎');
  const next = mode === 'next';
  const accepted = await submitTurn({
    files: [],
    tools: ['web'],
    session,
    request,
    retry: { current: null },
    reuse: [{ id, name: 'sample.pdf', size: 40 * 1024 ** 2, mime: 'application/pdf' }],
    current: next
      ? { id, title: 'Exemplo', project_id: null, pinned: false, archived: false }
      : undefined,
    project: next ? undefined : { id, title: 'Projeto' },
    setRows: (value) => {
      rows = typeof value === 'function' ? value(rows) : value;
    },
    setLive: skip,
    setBusy: (state) => {
      busy = state;
    },
    setError: (value) => {
      failed = Boolean(value);
    },
    notify: skip,
    onAccept: () => accepts++,
    onRecover: (key) => {
      recovered = key === id;
    },
  });
  return {
    sent,
    accepted,
    accepts,
    recovered,
    lookup,
    failed,
    answers: rows.filter((row) => row.role === 'assistant').length,
    settled: !busy && !request.current,
  };
}

export async function exercise(streams: Record<string, string[]>, session: Session, id: string) {
  const normal = streams.normal!;
  const opening = normal[0]!;
  const end = normal.at(-1)!;
  const cases = {
    ...streams,
    noReady: [end],
    doubleReady: [opening, ...normal],
    noTerminal: normal.slice(0, -1),
    doubleTerminal: [...normal, end],
    malformed: [opening, 'event: delta\ndata: {broken\n\n', end],
    unknown: [opening, 'event: added\ndata: {}\n\n', end],
  };
  const parser: Record<string, Awaited<ReturnType<typeof parse>>> = {};
  for (const [key, frames] of Object.entries(cases)) parser[key] = await parse(frames);
  const coordinator: Record<string, Awaited<ReturnType<typeof submit>>> = {};
  for (const mode of [
    'normal',
    'next',
    'reconcile',
    'abort',
    'noReady',
    'doubleReady',
    'noTerminal',
    'doubleTerminal',
    'quota',
  ]) {
    coordinator[mode] = await submit(
      (cases as Record<string, string[]>)[mode] ?? normal,
      session,
      id,
      mode,
    );
  }
  return { parser, coordinator };
}
