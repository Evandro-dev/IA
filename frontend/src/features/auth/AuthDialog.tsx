import type { ReactNode } from 'react';
import { Dialog } from '@shared/Dialog';
import { Showcase } from './Showcase';

function Brand() {
  return (
    <div className="mb-2 flex items-center justify-center gap-2 text-xl font-semibold tracking-tight">
      <svg
        aria-hidden="true"
        className="size-8"
        viewBox="0 0 32 32"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.8"
      >
        <circle cx="16" cy="16" r="11" />
        <ellipse cx="16" cy="16" rx="16" ry="5" transform="rotate(-36 16 16)" />
        <path
          fill="currentColor"
          stroke="none"
          d="M16 10Q16.5 15.5 21 16Q16.5 16.5 16 22Q15.5 16.5 11 16Q15.5 15.5 16 10"
        />
      </svg>
      Orion
    </div>
  );
}

export function AuthDialog({
  title,
  close,
  children,
}: {
  title: string;
  close: () => void;
  children: ReactNode;
}) {
  return (
    <Dialog title={title} close={close} brand={<Brand />} showcase={<Showcase />}>
      {children}
    </Dialog>
  );
}
