import type { z } from 'zod';
import type { paths } from './orion';
import type { identity, preferences } from '../src/shared/api/contracts/identity';
import type { chatInfo, message, Tool } from '../src/shared/api/contracts/chat';
import type { file } from '../src/shared/api/contracts/workspace';
import type { ComposerState } from '../src/features/chat/composer/composerTypes';

type Json<T extends { content: { 'application/json': unknown } }> =
  T['content']['application/json'];
type Accept<To, From extends To> = From;
type Chat = Json<paths['/api/v1/conversations/{id}']['get']['responses'][200]>;
type FileView = Json<paths['/api/v1/files/{id}']['get']['responses'][200]>;
type Session = Json<paths['/api/v1/auth/session']['get']['responses'][200]>;
type Message = Json<paths['/api/v1/conversations/{id}/messages']['get']['responses'][200]>[number];
type Settings = paths['/api/v1/settings'];
type First = Json<paths['/api/v1/conversations/responses']['post']['requestBody']>;
type Next = Json<paths['/api/v1/conversations/{id}/responses']['post']['requestBody']>;
type Sent = Pick<ComposerState, 'text'> & {
  request_id: string;
  attachments: z.output<typeof file>['id'][];
  mode: ComposerState['selectedMode'];
} & Partial<Record<Tool, true>>;

// Keep the response direction explicit. id:null and dynamic details are exercised at runtime.
export type Responses = [
  Accept<z.input<typeof file>, FileView>,
  Accept<z.input<typeof chatInfo>, Chat>,
  Accept<Omit<z.input<typeof message>, 'details'>, Omit<Message, 'details'>>,
  Accept<z.input<typeof identity>, NonNullable<Session>>,
  Accept<Session, z.output<typeof identity> | null>,
  Accept<z.input<typeof preferences>, Required<Json<Settings['get']['responses'][200]>>>,
];

// The coordinator's actual JSON is also round-tripped through Turn and FirstTurn.
export type Requests = [
  Accept<First, Sent & { project_id?: string }>,
  Accept<Next, Sent>,
  Accept<keyof Next, Tool>,
  Accept<keyof First, 'project_id'>,
  Accept<Json<Settings['put']['requestBody']>, z.output<typeof preferences>>,
];
