import { z } from 'zod';
import { change } from '@shared/api';

type Action =
  | 'login'
  | 'register'
  | 'link'
  | 'cancel_deletion'
  | 'verify_deletion'
  | 'verify_username'
  | 'verify_sessions';
const hosts: Record<string, string> = {
  github: 'github.com',
  google: 'accounts.google.com',
  microsoft: 'login.microsoftonline.com',
};
export async function start(
  name: string,
  csrf = '',
  action: Action = csrf ? 'link' : 'login',
  accepted_version?: string,
) {
  if (!Object.hasOwn(hosts, name)) throw new Error('Provedor indisponível.');
  const result = await change(
    'POST',
    (name === 'github' ? '/auth/oauth/' : '/auth/oidc/') + name + '/start',
    csrf,
    z.object({ url: z.url() }),
    { action, accepted_version },
  );
  const url = new URL(result.url);
  if (url.protocol !== 'https:' || url.username || url.password || url.host !== hosts[name])
    throw new Error('Provedor não autorizado.');
  location.assign(url);
}
