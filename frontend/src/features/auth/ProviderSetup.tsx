import { useState } from 'react';
import { ExternalLink } from 'lucide-react';

const registry = {
  google: {
    label: 'Google',
    url: 'https://console.cloud.google.com/auth/clients',
    hint: 'No Google Auth Platform, crie um cliente OAuth do tipo Aplicativo da Web.',
  },
  microsoft: {
    label: 'Microsoft',
    url: 'https://entra.microsoft.com/#view/Microsoft_AAD_RegisteredApps/CreateApplicationBlade',
    hint: 'No Microsoft Entra, registre um aplicativo Web que aceite contas pessoais da Microsoft.',
  },
  github: {
    label: 'GitHub',
    url: 'https://github.com/settings/applications/new',
    hint: 'No GitHub, crie um OAuth App. Use https://localhost:8443 como página inicial.',
  },
};
export const order = ['google', 'microsoft', 'github'] as const;
export type ProviderName = (typeof order)[number];

export function ProviderSetup({ name }: { name: ProviderName }) {
  const info = registry[name];
  const callback =
    'https://localhost:8443/api/v1/auth/' +
    (name === 'github' ? 'oauth' : 'oidc') +
    '/' +
    name +
    '/callback';
  const [status, setStatus] = useState('');
  return (
    <div className="grid gap-2 rounded-xl bg-soft px-4 py-3 text-sm" id="provider-setup">
      <strong>Configurar {info.label} no Orion</strong>
      <p>{info.hint} Cadastre este endereço de retorno.</p>
      <code className="select-all text-xs wrap-anywhere">{callback}</code>
      <button
        className="rounded-xl border border-control"
        type="button"
        onClick={() => {
          if (!navigator.clipboard) {
            setStatus('Selecione e copie o endereço acima.');
            return;
          }
          void navigator.clipboard
            .writeText(callback)
            .then(() => setStatus('Endereço copiado.'))
            .catch(() => setStatus('Selecione e copie o endereço acima.'));
        }}
      >
        Copiar endereço de retorno
      </button>
      {status && <span role="status">{status}</span>}
      <a href={info.url} target="_blank" rel="noopener noreferrer" className="gap-2 underline">
        Abrir console do {info.label}
        <ExternalLink size={15} aria-hidden />
      </a>
      <p>Com o ID e o segredo do aplicativo, execute na raiz do projeto.</p>
      <code className="select-all text-xs wrap-anywhere">
        {'.\\backend\\.venv\\Scripts\\python.exe ops/oauth.py ' + name}
      </code>
      <p className="text-xs text-muted">
        Use o segredo gerado pelo provedor. Nunca digite sua senha pessoal no assistente.
      </p>
    </div>
  );
}
