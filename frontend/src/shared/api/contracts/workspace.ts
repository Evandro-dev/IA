import { z } from 'zod';
export const item = z.object({ id: z.uuid(), title: z.string() });
export const file = z.object({ id: z.uuid(), name: z.string() });
export const task = z.object({
  id: z.uuid(),
  kind: z.string(),
  goal: z.string(),
  state: z.enum(['pending', 'queued', 'running', 'cancelled', 'failed', 'done']),
  result: z.record(z.string(), z.unknown()).nullable(),
});
export type Item = z.infer<typeof item>;
export type Task = z.infer<typeof task>;
export type Attachment = z.infer<typeof file>;
