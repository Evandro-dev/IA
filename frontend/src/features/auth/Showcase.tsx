import { useEffect, useState, type KeyboardEvent } from 'react';
import { Pause, Play } from 'lucide-react';
import { Gallery } from './showcase/Gallery';
import { Tasks } from './showcase/Tasks';

const slides = [
  {
    name: 'Projetos',
    caption: 'Organize cada projeto com suas conversas e arquivos.',
    type: 'projects',
  },
  {
    name: 'Biblioteca',
    caption: 'Reúna suas referências visuais e use-as em novas conversas.',
    type: 'images',
  },
  {
    name: 'Pesquisa',
    caption: 'Compare documentos e explore os dados da sua pesquisa.',
    type: 'reports',
  },
  {
    name: 'Tarefas',
    caption: 'Acompanhe suas tarefas e volte aos resultados quando quiser.',
    type: 'tasks',
  },
] as const;

export function Showcase() {
  const [index, select] = useState(0);
  const [paused, pause] = useState(false);
  const [hidden, hide] = useState(document.hidden);
  useEffect(() => {
    const visibility = () => hide(document.hidden);
    document.addEventListener('visibilitychange', visibility);
    return () => document.removeEventListener('visibilitychange', visibility);
  }, []);
  const slide = slides[index] ?? slides[0];
  function choose(i: number) {
    pause(true);
    select(i);
  }
  function navigate(event: KeyboardEvent<HTMLDivElement>) {
    const step = event.key === 'ArrowRight' ? 1 : event.key === 'ArrowLeft' ? -1 : 0;
    if (!step && event.key !== 'Home' && event.key !== 'End') return;
    event.preventDefault();
    const next = step
      ? (index + slides.length + step) % slides.length
      : event.key === 'Home'
        ? 0
        : slides.length - 1;
    choose(next);
    event.currentTarget.querySelectorAll('button')[next]?.focus();
  }
  return (
    <section
      aria-label="Recursos do Orion"
      aria-roledescription="carrossel"
      className="auth-showcase group"
      data-paused={paused || hidden}
    >
      <div className="relative min-h-0 flex-1 overflow-hidden" key={slide.type} aria-hidden="true">
        {slide.type === 'tasks' ? <Tasks /> : <Gallery type={slide.type} />}
      </div>
      <div className="px-6 pt-4 pb-3">
        <p
          className="min-h-[3.25rem] text-lg leading-[1.625rem] font-medium tracking-tight text-pretty"
          aria-live={paused ? 'polite' : 'off'}
          aria-atomic="true"
        >
          <span className="sr-only">
            {index + 1} de {slides.length}.{' '}
          </span>
          {slide.caption}
        </p>
        <div className="relative mt-1 flex items-center">
          <div
            className="flex flex-1 gap-2"
            onKeyDown={navigate}
            role="group"
            aria-label="Escolher slide"
          >
            {slides.map(({ name }, i) => (
              <button
                key={name}
                type="button"
                className="group/track flex h-11 min-w-0 flex-1 items-center rounded-md"
                aria-label={'Mostrar ' + name}
                aria-current={i === index ? 'true' : undefined}
                onClick={() => choose(i)}
              >
                <span className="block h-[3px] w-full overflow-hidden rounded-full bg-ink/15 group-hover/track:bg-ink/30">
                  {i <= index && (
                    <span
                      key={index}
                      className={
                        'block size-full origin-left rounded-full ' +
                        (i === index ? 'orion-progress bg-ink' : 'bg-muted/60')
                      }
                      onAnimationEnd={
                        i === index ? () => select((index + 1) % slides.length) : undefined
                      }
                    />
                  )}
                </span>
              </button>
            ))}
          </div>
          <button
            type="button"
            className="-mr-2 ml-2 grid size-8 place-items-center rounded-full text-muted hover:bg-ink/10 hover:text-ink motion-reduce:hidden"
            aria-label={paused ? 'Retomar slides' : 'Pausar slides'}
            onClick={() => pause(!paused)}
          >
            {paused ? (
              <Play size={14} fill="currentColor" />
            ) : (
              <Pause size={14} fill="currentColor" />
            )}
          </button>
        </div>
      </div>
    </section>
  );
}
