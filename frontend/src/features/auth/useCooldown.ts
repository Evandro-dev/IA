import { useEffect, useState } from 'react';

// An inactive tab can miss timer ticks. Only the API enforces the limit.
export function useCooldown() {
  const [remaining, setRemaining] = useState(0);
  const [deadline, until] = useState(0);
  function start(seconds: number) {
    setRemaining(seconds);
    until(seconds ? Date.now() + seconds * 1000 : 0);
  }
  useEffect(() => {
    if (!deadline) return;
    const tick = () => {
      const seconds = Math.max(0, Math.ceil((deadline - Date.now()) / 1000));
      setRemaining(seconds);
      if (!seconds) until(0);
    };
    const interval = window.setInterval(tick, 1000);
    document.addEventListener('visibilitychange', tick);
    return () => {
      window.clearInterval(interval);
      document.removeEventListener('visibilitychange', tick);
    };
  }, [deadline]);
  return [remaining, start] as const;
}
