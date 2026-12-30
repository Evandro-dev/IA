import { memo, useLayoutEffect, useRef, useState, useSyncExternalStore } from 'react';
import { ArrowDown } from 'lucide-react';
import type { Message } from '@shared/api';
import type { MemoryStore } from '@shared/storage';
import { Bubble } from './messages/Bubble';

const Transcript = memo(function Transcript({ rows }: { rows: Message[] }) {
  return rows.map((row) => <Bubble key={row.id} row={row} />);
});

export function Messages({
  rows,
  live: stream,
  older,
}: {
  rows: Message[];
  live: MemoryStore<{ text: string }>;
  older?: () => void;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const { text: live } = useSyncExternalStore(stream.subscribe, stream.get);
  const [stick, setStick] = useState(true);
  const anchor = useRef<{ node: HTMLElement; top: number } | null>(null);
  useLayoutEffect(() => {
    const node = ref.current;
    if (!node) return;
    const point = anchor.current;
    if (point && node.contains(point.node)) {
      node.scrollTop += point.node.getBoundingClientRect().top - point.top;
      anchor.current = null;
    } else if (stick) node.scrollTop = node.scrollHeight;
  }, [rows, live, stick]);
  return (
    <div className="relative flex min-h-0 flex-1">
      <div
        ref={ref}
        id="chat-feed"
        role="log"
        aria-label="Mensagens"
        className="min-h-0 flex-1 overflow-y-auto"
        onScroll={(e) => {
          const n = e.currentTarget;
          setStick(n.scrollHeight - n.scrollTop - n.clientHeight < 100);
        }}
      >
        <div className="mx-auto grid max-w-3xl grid-cols-1 gap-5 px-4 py-8">
          {older && (
            <button
              className="mx-auto text-sm underline"
              onClick={() => {
                const node = ref.current?.querySelector<HTMLElement>('article');
                if (node) anchor.current = { node, top: node.getBoundingClientRect().top };
                older();
              }}
            >
              Mensagens anteriores
            </button>
          )}
          <Transcript rows={rows} />
          {live && <article className="whitespace-pre-wrap wrap-anywhere">{live}</article>}
        </div>
      </div>
      {!stick && (
        <button
          type="button"
          aria-label="Ir para a última mensagem"
          className="absolute bottom-2 left-1/2 grid size-10 -translate-x-1/2 place-items-center rounded-full border border-line bg-panel shadow-sm hover:bg-soft"
          onClick={() => setStick(true)}
        >
          <ArrowDown size={17} />
        </button>
      )}
    </div>
  );
}
