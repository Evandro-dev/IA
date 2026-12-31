import { z } from 'zod';
import { file, item } from './workspace';
export const capabilities = z.object({
  enabled: z.boolean(),
  provider: z.enum(['mock', 'openai', 'disabled']).optional(),
  models: z.object({ fast: z.string(), auto: z.string(), thinking: z.string() }),
  web: z.boolean(),
  code: z.boolean(),
  file_search: z.boolean(),
  image: z.boolean(),
  max_document_bytes: z.number().int().positive().nullish(),
  max_mb: z.number().int().min(1).max(512),
});
export const chatInfo = item.extend({
  project_id: z.uuid().nullable(),
  pinned: z.boolean(),
  archived: z.boolean(),
  state: z.string().nullish(),
});
export type Chat = z.infer<typeof chatInfo>;
export const ready = z.object({ conversation_id: z.uuid(), title: z.string() });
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
export type Capabilities = z.infer<typeof capabilities>;
export type Tool = 'code' | 'web' | 'image' | 'file_search';
export type Message = z.infer<typeof message>;
