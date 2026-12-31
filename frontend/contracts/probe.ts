import { text } from 'node:stream/consumers';
import { exercise } from './streaming.ts';
import { identity, preferences } from '../src/shared/api/contracts/identity.ts';
import { capabilities, chatInfo, message } from '../src/shared/api/contracts/chat.ts';
import { file, reusableFile } from '../src/shared/api/contracts/workspace.ts';
import { attachmentError } from '../src/features/chat/composer/attachments.ts';

const data = JSON.parse(await text(process.stdin)) as {
  streams: Record<string, string[]>;
  identity: Record<string, unknown>;
  withoutId: unknown;
  nullId: unknown;
  chat: unknown;
  file: { id: string };
  message: unknown;
  settings: unknown;
  capabilities: { max_mb: number };
};
const session = identity.parse(data.identity);
const projected = file.safeParse(data.file);
const zod = {
  present: Boolean(session.id),
  omitted: identity.safeParse(data.withoutId).success,
  nullable: identity.safeParse(data.nullId).success,
  guest: identity.nullable().safeParse(null).success,
  invalidId: !identity.safeParse({ ...data.identity, id: 'invalid' }).success,
  projected:
    projected.success &&
    projected.data.id === data.file.id &&
    Object.keys(projected.data).sort().join() === 'id,name',
  chat: chatInfo.safeParse(data.chat).success,
  message: message.safeParse(data.message).success,
  preferences: preferences.safeParse(data.settings).success,
  capabilities: capabilities.safeParse(data.capabilities).success,
  badMode: !preferences.safeParse({ mode: 'unknown' }).success,
};
const combinedLimit = attachmentError(
  [{ name: 'sample.pdf', size: 30 * 1024 ** 2 } as File],
  [reusableFile.parse(data.file)],
  data.capabilities.max_mb,
);
const results = await exercise(data.streams, session, data.file.id);
process.stdout.write(JSON.stringify({ zod, combinedAllowed: combinedLimit === '', ...results }));
