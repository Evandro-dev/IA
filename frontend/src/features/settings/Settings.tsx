import { useState, lazy, Suspense } from 'react';
import { Link } from 'react-router';
import {
  ChevronDown,
  UserRound,
  SlidersHorizontal,
  ShieldCheck,
  MonitorSmartphone,
  HardDrive,
  Sparkles,
} from 'lucide-react';
import type { AccountProps } from '../account/Account';
import type { Appearance } from '../sidebar/preferences';
import { General } from './General';
import type { ModeControl } from './useResponseMode';

const Account = lazy(() => import('../account/Account').then((m) => ({ default: m.Account })));
const Devices = lazy(() => import('../account/Devices').then((m) => ({ default: m.Devices })));
const Security = lazy(() => import('../account/Security').then((m) => ({ default: m.Security })));
const MemoryPanel = lazy(() =>
  import('../memory/MemoryPanel').then((m) => ({ default: m.MemoryPanel })),
);
const Storage = lazy(() => import('../library/Storage').then((m) => ({ default: m.Storage })));

const sections = [
  ['general', 'Geral', SlidersHorizontal, 'Ajuste a aparência e o comportamento do chat.'],
  ['account', 'Conta', UserRound, 'Confira os detalhes da sua conta.'],
  [
    'personalization',
    'Personalização',
    Sparkles,
    'Escolha o que a plataforma deve lembrar sobre você.',
  ],
  [
    'security',
    'Segurança e login',
    ShieldCheck,
    'Gerencie como você entra na conta e revise os acessos.',
  ],
  [
    'devices',
    'Dispositivos',
    MonitorSmartphone,
    'Confira as sessões em que a sua conta está conectada.',
  ],
  [
    'storage',
    'Armazenamento',
    HardDrive,
    'Acompanhe o espaço utilizado e gerencie seus arquivos locais.',
  ],
] as const;

export function Settings({
  visual,
  mode,
  section,
  ...props
}: AccountProps & { visual: Appearance; mode: ModeControl; section: string }) {
  const [expanded, expand] = useState(false);
  const selected = sections.find(([id]) => id === section);
  return (
    <div className="grid min-w-0 gap-6 lg:grid-cols-[12.5rem_minmax(0,1fr)] lg:gap-10 xl:gap-14">
      <div className="min-w-0 lg:sticky lg:top-5 lg:self-start">
        <h1 className="text-lg font-semibold tracking-tight md:mb-4 md:px-1">
          {visual.mobile ? (
            <button
              className="flex min-h-11 items-center gap-2"
              aria-expanded={expanded}
              aria-controls="settings-navigation"
              onClick={() => expand(!expanded)}
            >
              Configurações
              <ChevronDown size={17} className={expanded ? 'rotate-180' : ''} />
            </button>
          ) : (
            'Configurações'
          )}
        </h1>
        <nav
          id="settings-navigation"
          className={visual.mobile && !expanded ? 'hidden' : 'flex flex-wrap gap-1 lg:grid'}
          aria-label="Configurações"
        >
          {sections.map(([id, label, Icon]) => (
            <Link
              key={id}
              onClick={() => expand(false)}
              to={'/settings/' + id}
              aria-current={id === section ? 'page' : undefined}
              className="nav-item w-fit max-w-full px-2.5 aria-[current=page]:font-medium lg:w-full"
            >
              <Icon size={17} aria-hidden />
              {label}
            </Link>
          ))}
        </nav>
      </div>
      <section key={section} className="min-w-0 text-sm">
        <h2 className="text-[1.375rem] leading-7 font-semibold tracking-tight">
          {selected?.[1] ?? 'Página indisponível'}
        </h2>
        <p className="mt-1.5 text-muted">{selected?.[3]}</p>
        <Suspense
          fallback={
            <p className="mt-6 text-muted" role="status">
              Carregando…
            </p>
          }
        >
          {section === 'general' && <General visual={visual} mode={mode} />}
          {section === 'account' && <Account {...props} />}
          {section === 'security' && <Security {...props} />}
          {section === 'devices' && <Devices {...props} />}
          {section === 'personalization' && (
            <div className="mt-8">
              <MemoryPanel session={props.session} />
            </div>
          )}
          {section === 'storage' && <Storage session={props.session} />}
        </Suspense>
      </section>
    </div>
  );
}
