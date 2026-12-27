import axios from 'axios';
import { z } from 'zod';
import { EventSourceParserStream } from 'eventsource-parser/stream';

export const preferences = z.object({ mode: z.enum(['auto', 'thinking', 'fast']) });
export const identity = z.object({
  id: z.uuid().optional(),
  display_name: z.string().nullish(),
  expires_at: z.string().nullish(),
  method: z.string().optional(),
  has_password: z.boolean().optional(),
  username: z.string(),
  csrf: z.string(),
  admin: z.boolean(),
});
export const capabilities = z.object({
  enabled: z.boolean(),
  provider: z.enum(['mock', 'openai', 'disabled']).optional(),
  models: z.object({ fast: z.string(), auto: z.string(), thinking: z.string() }),
  web: z.boolean(),
  code: z.boolean(),
  file_search: z.boolean(),
  image: z.boolean(),
  max_mb: z.number(),
});
export const item = z.object({ id: z.uuid(), title: z.string() });
export const chatInfo = item.extend({
  project_id: z.uuid().nullable(),
  pinned: z.boolean(),
  archived: z.boolean(),
  state: z.string().nullish(),
});
export type Chat = z.infer<typeof chatInfo>;
const ready = z.object({ conversation_id: z.uuid(), title: z.string() });
export const file = z.object({ id: z.uuid(), name: z.string() });
const source = z.object({
  label: z.string(),
  url: z.string().nullish(),
  snippet: z.string().nullish(),
});
export const details = z.object({
  simulated: z.boolean().optional(),
  files: file.array().optional(),
  analysis: z.object({ code: z.string(), status: z.string() }).array().optional(),
  annotations: z
    .object({
      type: z.string().optional(),
      start_index: z.number().nullish(),
      end_index: z.number().nullish(),
      url: z.string().nullish(),
      title: z.string().nullish(),
    })
    .array()
    .optional(),
  sources: source.array().optional(),
  activity: z.object({ title: z.string(), status: z.string().nullish() }).array().optional(),
  model: z.string().optional(),
  input: z.number().optional(),
  output: z.number().optional(),
  estimated_microusd: z.number().nullish(),
});
export const message = z.object({
  role: z.enum(['user', 'assistant']),
  id: z.uuid(),
  text: z.string(),
  details,
  state: z.string().nullish(),
});
export const task = z.object({
  id: z.uuid(),
  kind: z.string(),
  goal: z.string(),
  state: z.enum(['pending', 'queued', 'running', 'cancelled', 'failed', 'done']),
  result: z.record(z.string(), z.unknown()).nullable(),
});
export type Session = z.infer<typeof identity>;
export type Capabilities = z.infer<typeof capabilities>;
export type Tool = 'code' | 'web' | 'image' | 'file_search';
export type Item = z.infer<typeof item>;
export type Message = z.infer<typeof message>;
export type Task = z.infer<typeof task>;
export type Attachment = z.infer<typeof file>;
export const base = '/api/v1';
const http = axios.create({ baseURL: base, timeout: 15000, allowAbsoluteUrls: false });
http.interceptors.response.use(undefined, (e: unknown) => {
  if (axios.isAxiosError(e) && e.response?.status === 401 && !e.config?.url?.startsWith('/auth/'))
    window.dispatchEvent(new Event('ia-session-check'));
  throw e;
});
export function explain(e: unknown) {
  if (axios.isAxiosError<unknown>(e)) return errorMessage(e.response?.data);
  return e instanceof Error && !(e instanceof z.ZodError)
    ? e.message
    : 'Falha ao processar a resposta.';
}
function errorMessage(data: unknown) {
  const parsed = z.object({ message: z.string() }).safeParse(data);
  return parsed.success ? parsed.data.message : 'Servidor indisponível. Verifique a conexão.';
}
export async function get<T>(
  path: string,
  schema: z.ZodType<T>,
  signal?: AbortSignal,
  activity = false,
) {
  const response = await http.get<unknown>(path, {
    signal,
    headers: activity ? { 'X-IA-Activity': '1' } : undefined,
  });
  return schema.parse(response.data);
}
function headers(csrf: string) {
  return { 'X-CSRF-Token': csrf, 'X-Client-Request-Id': crypto.randomUUID() };
}
export async function change<T>(
  method: 'POST' | 'DELETE' | 'PATCH' | 'PUT',
  path: string,
  csrf: string,
  schema: z.ZodType<T>,
  data?: unknown,
  signal?: AbortSignal,
) {
  const response = await http.request<unknown>({
    method,
    url: path,
    data,
    headers: headers(csrf),
    signal,
  });
  return schema.parse(response.data);
}
export async function upload(
  input: File,
  csrf: string,
  signal: AbortSignal,
  progress: (n: number) => void,
) {
  const form = new FormData();
  form.append('file', input);
  const res = await http.post<unknown>('/files', form, {
    signal,
    headers: headers(csrf),
    timeout: 120000,
    onUploadProgress: (e) => progress(Math.round((e.progress ?? 0) * 100)),
  });
  return file.parse(res.data);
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
