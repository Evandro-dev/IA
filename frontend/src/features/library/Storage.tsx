import { useState } from 'react';
import { Link } from 'react-router';
import { ChevronRight, FileText, ImageIcon, ArrowLeft, RefreshCw } from 'lucide-react';
import type { Session } from '@shared/api';
import { Group } from '../settings/Rows';
import { LoadState } from '../settings/LoadState';
import { useResource } from '../settings/useResource';
import { Library } from '../Library';
import { Maintenance } from './Maintenance';
import { categories, labels, size, usage, type Category } from './storageReport';

export function Storage({ session }: { session: Session }) {
  const [category, select] = useState<Category>();
  const summary = useResource('/files/storage/usage?offset=0', usage);
  const data = summary.value;
  if (category)
    return (
      <div className="mt-6">
        <button
          className="mb-5 flex items-center gap-2 text-muted hover:text-ink"
          onClick={() => {
            select(undefined);
            summary.reload();
          }}
        >
          <ArrowLeft size={16} />
          Visão geral
        </button>
        <h3 className="mb-3 font-semibold">{labels[category]}</h3>
        <Library session={session} category={category} />
      </div>
    );
  return (
    <>
      <LoadState {...summary} />
      {data && (
        <>
          <div className="mt-8">
            <div className="flex items-center justify-between gap-3">
              <p>
                <strong>{size(data.used)}</strong> de {size(data.limit)} usados
              </p>
              <button
                className="grid size-10 shrink-0 place-items-center rounded-full hover:bg-soft"
                aria-label="Atualizar armazenamento"
                onClick={summary.reload}
              >
                <RefreshCw size={16} />
              </button>
            </div>
            <progress
              aria-label="Cota de armazenamento"
              className="storage-meter"
              value={data.used}
              max={data.limit}
            />
            <p className="mt-2 text-xs leading-5 text-muted">
              Cada arquivo é contado uma vez, mesmo quando tem vários vínculos.
            </p>
            {data.pending > 0 && (
              <p className="mt-1 text-xs text-muted">{size(data.pending)} aguardando limpeza.</p>
            )}
            {data.used >= data.limit && (
              <p role="alert" className="mt-2 text-danger">
                Cota atingida. Revise seus arquivos para liberar espaço. Os arquivos vinculados
                serão preservados.
              </p>
            )}
          </div>
          <Group title="Gerenciar armazenamento">
            {categories.map((key) => {
              const group = data.categories[key];
              const Icon = key === 'files' ? FileText : ImageIcon;
              return (
                <button
                  key={key}
                  className="settings-action flex items-center gap-3 py-4"
                  onClick={() => select(key)}
                >
                  <Icon size={19} aria-hidden />
                  <span className="flex-1">
                    <span className="block font-medium">{labels[key]}</span>
                    <span className="mt-1 block text-[13px] text-muted">
                      {size(group.bytes)} · {group.count}{' '}
                      {key === 'files'
                        ? group.count === 1
                          ? 'arquivo'
                          : 'arquivos'
                        : group.count === 1
                          ? 'imagem'
                          : 'imagens'}{' '}
                      · {group.links} {group.links === 1 ? 'vínculo' : 'vínculos'}
                    </span>
                  </span>
                  <ChevronRight className="text-muted" size={17} />
                </button>
              );
            })}
          </Group>
          <p className="mt-4 text-[13px] text-muted">
            Para anexar um arquivo a uma conversa, abra a{' '}
            <Link to="/library" className="font-medium text-ink underline">
              Biblioteca
            </Link>
            .
          </p>
        </>
      )}
      <Maintenance session={session} refresh={summary.reload} />
    </>
  );
}
