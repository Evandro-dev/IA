import { Report } from './Report';

const covers = [
  {
    image: 'forest',
    title: 'Mata Viva',
    eyebrow: 'Guia de campo',
    style:
      'absolute inset-0 grid place-content-center bg-black/25 text-center font-serif text-white',
  },
  {
    image: 'house',
    title: 'Forma',
    eyebrow: 'Interiores',
    style:
      'absolute inset-y-0 left-0 flex w-[44%] flex-col justify-center bg-stone-100 pl-[5cqw] text-stone-800',
  },
  {
    image: 'stars',
    title: 'COSMOS',
    eyebrow: 'Atlas do céu',
    style:
      'absolute inset-0 grid place-content-center bg-black/15 text-center font-light tracking-[.16em] text-white',
  },
  {
    image: 'snow',
    title: 'Horizontes',
    eyebrow: 'Expedições',
    style:
      'absolute inset-0 flex flex-col justify-end bg-linear-to-t from-black/70 to-transparent p-[7cqw] font-serif text-white',
  },
  {
    image: 'food',
    title: 'À mesa',
    eyebrow: 'Caderno de receitas',
    style:
      'absolute inset-y-0 right-0 flex w-1/2 flex-col items-center justify-center bg-orange-100 font-serif italic text-red-950',
  },
  {
    image: 'books',
    title: 'Entrelinhas',
    eyebrow: 'Clube de leitura',
    style:
      'absolute inset-0 grid place-content-center bg-black/35 text-center font-serif text-white',
  },
] as const;
const photos = ['lake', 'desert', 'light', 'leaves', 'city', 'ocean'] as const;

function Picture({ name }: { name: string }) {
  return (
    <img
      loading="lazy"
      alt=""
      draggable={false}
      width={480}
      height={270}
      className="size-full object-cover"
      src={new URL(`./images/${name}.webp`, import.meta.url).href}
    />
  );
}

function Cover({ project }: { project: (typeof covers)[number] }) {
  return (
    <>
      <Picture name={project.image} />
      <div className={project.style}>
        <span className="font-sans text-[3.1cqw] tracking-[.18em] uppercase">
          {project.eyebrow}
        </span>
        <span className="my-[2cqw] text-[10cqw] leading-tight">{project.title}</span>
        <span className="mt-[2cqw] h-px w-[10cqw] justify-self-center bg-current" />
      </div>
    </>
  );
}

export function Gallery({ type }: { type: 'projects' | 'images' | 'reports' }) {
  return (
    <div className="absolute inset-0 flex items-center justify-center gap-2 px-4">
      {[0, 1].map((column) => (
        <div key={column} className="flex min-w-0 flex-1 flex-col gap-2 first:pb-10 last:pt-10">
          {[0, 1, 2].map((row) => {
            const i = column * 3 + row;
            const cover = covers[i];
            const image = photos[i];
            return (
              <div
                key={i}
                className="showcase-card relative aspect-video overflow-hidden rounded-[10px] border border-ink/10 bg-panel shadow-md [container-type:inline-size]"
              >
                {type === 'projects' && cover && <Cover project={cover} />}
                {type === 'images' && image && (
                  <div className="showcase-photo size-full">
                    <Picture name={image} />
                  </div>
                )}
                {type === 'reports' && <Report index={i} />}
              </div>
            );
          })}
        </div>
      ))}
    </div>
  );
}
