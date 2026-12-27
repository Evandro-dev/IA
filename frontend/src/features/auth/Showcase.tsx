import { useState } from 'react';
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  Brain,
  FolderOpen,
  History,
  ListChecks,
  Paperclip,
} from 'lucide-react';
import { Orbit } from './Orbit';

const slides = [
  {
    name: 'Histórico',
    title: 'Retome de onde parou.',
    body: 'Pesquise suas conversas e fixe as que você quer manter por perto.',
    icon: History,
    example: 'Roteiro de observação',
    detail: 'Conversa fixada',
  },
  {
    name: 'Projetos',
    title: 'Junte as ideias de um projeto.',
    body: 'Organize conversas relacionadas no mesmo projeto e encontre o contexto de cada uma.',
    icon: FolderOpen,
    example: 'Guia do céu noturno',
    detail: 'Projeto',
  },
  {
    name: 'Memória',
    title: 'Escolha o que lembrar.',
    body: 'Revise as memórias salvas e remova as que já não fazem sentido para você.',
    icon: Brain,
    example: 'Prefiro exemplos curtos.',
    detail: 'Memória salva',
  },
  {
    name: 'Biblioteca',
    title: 'Encontre seus arquivos.',
    body: 'Consulte os itens da sua biblioteca e volte a usar o que já salvou.',
    icon: BookOpen,
    example: 'Atlas das constelações',
    detail: 'Biblioteca',
  },
  {
    name: 'Anexos',
    title: 'Dê contexto à conversa.',
    body: 'Anexe um documento ao enviar sua mensagem. O arquivo fica associado à conversa.',
    icon: Paperclip,
    example: 'mapa-celeste.pdf',
    detail: 'Anexo da conversa',
  },
  {
    name: 'Tarefas',
    title: 'Acompanhe cada tarefa.',
    body: 'Confira o estado das tarefas e consulte os resultados das que já terminaram.',
    icon: ListChecks,
    example: 'Revisar roteiro de campo',
    detail: 'Tarefa concluída',
  },
] as const;
export function Showcase() {
  const [index, show] = useState(0);
  const slide = slides[index] ?? slides[0];
  function move(delta: number) {
    show((i) => (i + delta + slides.length) % slides.length);
  }
  return (
    <section
      aria-label="Recursos do Orion"
      aria-roledescription="carrossel"
      className="auth-showcase"
      onKeyDown={(event) => {
        if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
          event.preventDefault();
          move(event.key === 'ArrowRight' ? 1 : -1);
        }
      }}
    >
      <Orbit />
      <div className="relative flex items-center gap-3 text-xs font-medium tracking-[.16em] uppercase">
        <span className="size-1.5 rounded-full bg-orion-ice" />
        {slide.name}
      </div>
      <div className="relative flex flex-1 items-center justify-center" aria-hidden="true">
        <div className="flex w-full max-w-[18rem] items-center gap-4 rounded-2xl border border-white/25 bg-orion-night/65 px-5 py-5 shadow-2xl backdrop-blur-lg">
          <span className="grid size-11 shrink-0 place-items-center rounded-xl bg-white/10 text-orion-ice">
            <slide.icon size={23} />
          </span>
          <div>
            <p className="text-sm font-medium">{slide.example}</p>
            <p className="mt-1 text-xs text-orion-ice">{slide.detail}</p>
          </div>
        </div>
      </div>
      <div className="relative min-h-36" aria-live="polite" aria-atomic="true">
        <span className="sr-only">
          {index + 1} de {slides.length} · {slide.name}
        </span>
        <h3 className="max-w-xs text-3xl leading-[1.12] font-semibold tracking-tight text-balance">
          {slide.title}
        </h3>
        <p className="mt-3 max-w-[22rem] text-sm leading-6 text-orion-ice">{slide.body}</p>
      </div>
      <div className="relative mt-5 flex items-center justify-between">
        <div className="-ml-2 flex">
          {slides.map(({ name }, i) => (
            <button
              type="button"
              key={name}
              aria-label={'Mostrar ' + name}
              aria-current={index === i ? 'true' : undefined}
              onClick={() => show(i)}
              className="group grid h-11 w-7 place-items-center rounded-lg"
            >
              <span className="h-1.5 w-1.5 rounded-full bg-white/50 group-hover:bg-white group-aria-[current=true]:w-6 group-aria-[current=true]:bg-white motion-safe:transition-all" />
            </button>
          ))}
        </div>
        <div className="flex gap-2">
          <button
            className="auth-arrow"
            type="button"
            aria-label="Recurso anterior"
            onClick={() => move(-1)}
          >
            <ArrowLeft size={17} />
          </button>
          <button
            className="auth-arrow"
            type="button"
            aria-label="Próximo recurso"
            onClick={() => move(1)}
          >
            <ArrowRight size={17} />
          </button>
        </div>
      </div>
    </section>
  );
}
