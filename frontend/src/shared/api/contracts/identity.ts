import { z } from 'zod';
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
export type Session = z.infer<typeof identity>;
