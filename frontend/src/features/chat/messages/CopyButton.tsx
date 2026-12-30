import { useState, useEffect } from 'react';
import { Check, Copy } from 'lucide-react';
import { icon } from '@shared/Dialog';

export function CopyButton({ text, code = false }: { text: string; code?: boolean }) {
  const [status, feedback] = useState('');
  useEffect(() => {
    if (!status) return;
    const timer = setTimeout(() => feedback(''), 3000);
    return () => clearTimeout(timer);
  }, [status]);
  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      feedback('Copiado');
    } catch {
      feedback('Não foi possível copiar. Selecione o texto manualmente.');
    }
  }
  const Icon = status === 'Copiado' ? Check : Copy;
  return (
    <div className="flex min-w-0 flex-wrap items-center gap-1 text-xs">
      <button
        type="button"
        className={code ? 'flex items-center gap-1 py-2' : icon}
        aria-label={code ? 'Copiar código' : 'Copiar resposta'}
        onClick={() => void copy()}
      >
        <Icon size={15} aria-hidden />
        {code && !status && 'Copiar'}
      </button>
      <span role="status">{status}</span>
    </div>
  );
}
