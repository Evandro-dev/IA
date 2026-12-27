import type { ReactNode } from 'react';
import { ChevronRight } from 'lucide-react';
import { Link } from 'react-router';

export function Group({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="mt-8 min-w-0 first:mt-6">
      <h3 className="border-b border-line pb-3 text-sm font-semibold">{title}</h3>
      <div className="divide-y divide-line">{children}</div>
    </section>
  );
}

type RowProps = { label: string; description?: ReactNode; children?: ReactNode };
export function Row({ label, description, children }: RowProps) {
  return (
    <span className="flex min-h-16 min-w-0 flex-wrap items-center justify-between gap-x-4 gap-y-2 py-3 text-sm">
      <span className="min-w-0 flex-[1_1_10rem] wrap-anywhere">
        <span className="block font-medium">{label}</span>
        {description && (
          <span className="mt-0.5 block text-[13px] leading-5 text-muted">{description}</span>
        )}
      </span>
      {children && (
        <span className="flex min-w-0 max-w-full items-center gap-2 wrap-anywhere sm:max-w-[52%] sm:text-right">
          {children}
        </span>
      )}
    </span>
  );
}
export function RowLink({ to, children, ...props }: RowProps & { to: string }) {
  return (
    <Link to={to} className="settings-action">
      <Row {...props}>
        {children}
        <ChevronRight size={16} className="text-muted" aria-hidden />
      </Row>
    </Link>
  );
}

export function Switch({
  checked,
  toggle,
  label,
  disabled,
}: {
  checked: boolean;
  toggle: () => void;
  label: string;
  disabled?: boolean;
}) {
  return (
    <button
      role="switch"
      type="button"
      aria-checked={checked}
      aria-label={label}
      onClick={toggle}
      disabled={disabled}
      className="group grid min-h-11 min-w-11 place-items-center rounded-full disabled:opacity-50"
    >
      <span className="flex h-6 w-10 items-center rounded-full bg-control p-0.5 group-aria-checked:bg-switch">
        <span className="size-5 rounded-full bg-white shadow-sm group-aria-checked:translate-x-4 motion-safe:transition-transform" />
      </span>
    </button>
  );
}
