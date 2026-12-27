import { useEffect, useRef, useState } from 'react';
import { Check, Mic, X } from 'lucide-react';
import { icon } from '@shared/Dialog';
type Recognition = {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  start(): void;
  stop(): void;
  abort(): void;
  onresult: ((e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onend: (() => void) | null;
  onerror: (() => void) | null;
};
declare global {
  interface Window {
    SpeechRecognition?: new () => Recognition;
    webkitSpeechRecognition?: new () => Recognition;
  }
}
export function Dictation({
  append,
  offline,
  disabled,
}: {
  append: (text: string) => void;
  disabled: boolean;
  offline: boolean;
}) {
  const recorder = useRef<Recognition | null>(null);
  const [transcript, setTranscript] = useState<string | null>(null);
  const [error, setError] = useState('');
  function stop() {
    const current = recorder.current;
    if (current) {
      current.onerror = null;
      current.onresult = null;
      current.onend = null;
      current.abort();
      recorder.current = null;
    }
  }
  useEffect(() => stop, []);
  function start() {
    const Speech = window.SpeechRecognition ?? window.webkitSpeechRecognition;
    if (!Speech) {
      setError('Ditado indisponível neste navegador.');
      return;
    }
    setError('');
    const current = new Speech();
    current.lang = 'pt-BR';
    current.continuous = true;
    current.interimResults = true;
    recorder.current = current;
    current.onresult = (e) =>
      setTranscript(Array.from(e.results, (r) => r[0]?.transcript ?? '').join(' '));
    current.onerror = () => {
      stop();
      setTranscript(null);
      setError('Não foi possível usar o microfone.');
    };
    current.onend = () => {
      recorder.current = null;
    };
    try {
      current.start();
      setTranscript('');
    } catch {
      stop();
      setError('Confira a permissão do microfone.');
    }
  }
  return (
    <>
      <button
        aria-label="Ditar com voz"
        disabled={disabled || offline}
        title={
          offline
            ? 'Ditado indisponível no modo local. O navegador pode enviar áudio a terceiros.'
            : 'Ditar pelo serviço de voz do navegador'
        }
        type="button"
        className={icon}
        onClick={start}
      >
        <Mic size={19} />
      </button>
      {error && (
        <button
          className="absolute bottom-full right-0 rounded-xl bg-soft p-3 text-sm"
          type="button"
          onClick={() => setError('')}
        >
          {error} ×
        </button>
      )}
      {transcript !== null && (
        <div className="absolute inset-0 flex items-center gap-2 rounded-3xl bg-panel p-4">
          <span className="size-3 animate-pulse rounded-full bg-red-500" />
          <span className="max-h-20 flex-1 overflow-auto">{transcript || 'Ouvindo…'}</span>
          <button
            className={icon}
            type="button"
            aria-label="Cancelar ditado"
            onClick={() => {
              stop();
              setTranscript(null);
            }}
          >
            <X />
          </button>
          <button
            type="button"
            className={icon}
            aria-label="Confirmar ditado"
            onClick={() => {
              stop();
              append(transcript);
              setTranscript(null);
            }}
          >
            <Check />
          </button>
        </div>
      )}
    </>
  );
}
