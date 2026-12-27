import { Dialog, primary } from './Dialog';
export function Confirm({
  title,
  detail,
  action,
  close,
  accept,
}: {
  title: string;
  detail: string;
  action: string;
  close: () => void;
  accept: () => void;
}) {
  return (
    <Dialog title={title} close={close}>
      <p className="text-sm leading-relaxed text-muted">{detail}</p>
      <div className="mt-6 flex flex-wrap justify-end gap-3">
        <button
          data-initial-focus="true"
          className="rounded-full border border-control px-4 py-2 text-sm"
          onClick={close}
        >
          Cancelar
        </button>
        <button className={primary} onClick={accept}>
          {action}
        </button>
      </div>
    </Dialog>
  );
}
