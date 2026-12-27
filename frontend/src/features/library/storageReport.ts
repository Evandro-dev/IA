import { z } from 'zod';
import { file } from '@shared/api';
export const categories = ['files', 'images'] as const;
export type Category = (typeof categories)[number];
export const labels = { files: 'Arquivos', images: 'Imagens' };
const group = z.object({ bytes: z.number(), links: z.number(), count: z.number() });
export const usage = z.object({
  used: z.number(),
  limit: z.number().positive(),
  pending: z.number(),
  has_more: z.boolean(),
  categories: z.object({ files: group, images: group }),
  files: file
    .extend({
      size: z.number(),
      state: z.enum(['temporary', 'permanent', 'library', 'project']),
      project_id: z.uuid().nullable(),
      conversation_id: z.uuid().nullable(),
      expires_at: z.string().nullable(),
      remote_expires_at: z.string().nullable(),
    })
    .array(),
});
export type Report = z.infer<typeof usage>;
export function size(bytes: number) {
  const units = ['B', 'KiB', 'MiB', 'GiB', 'TiB'];
  let n = 0;
  while (bytes >= 1024 && n < units.length - 1) {
    bytes /= 1024;
    n++;
  }
  return bytes.toLocaleString('pt-BR', { maximumFractionDigits: 2 }) + ' ' + units[n];
}
