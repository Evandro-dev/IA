import { z } from 'zod';
export const accessOptions = z.object({
  registration_mode: z.enum(['closed', 'public']),
  provider_setup: z.boolean().default(false),
  providers: z.array(z.enum(['google', 'microsoft', 'github'])),
  recovery_enabled: z.boolean(),
  version: z.string(),
  documents: z.object({ terms: z.string(), privacy: z.string() }).nullable(),
});
export const proofResult = z.object({
  next: z.enum(['reset', 'email', 'old', 'signup', 'recovery']),
  csrf: z.string().min(1),
});
export const notice = z.strictObject({ message: z.string().min(1) });
export const recoveryAddress = z.object({ email: z.string().nullable() });
