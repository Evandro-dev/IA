import axios from 'axios';
import { z } from 'zod';
import { file } from './contracts/workspace';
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
export function errorMessage(data: unknown) {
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
export function headers(csrf: string) {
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
