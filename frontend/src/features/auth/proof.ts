import { useSyncExternalStore } from 'react';

// Fragments never go to the API or router state on the initial load. A second
// link in the same tab can be a fragment-only navigation with no new document.
let version = 0;
let value: { purpose: string; token: string } | null = null;
const subscribers = new Set<() => void>();
function read() {
  if (location.pathname !== '/verify' || !location.hash) return;
  const match = location.hash.match(
    /^#(invite|register|reset|email|old|signup|recovery)\/([\w-]{40,64})$/,
  );
  history.replaceState(history.state, '', '/verify');
  value = match?.[1] && match[2] ? { purpose: match[1], token: match[2] } : null;
  version++;
  subscribers.forEach((notify) => notify());
}
read();
window.addEventListener('hashchange', read);
function subscribe(notify: () => void) {
  subscribers.add(notify);
  return () => {
    subscribers.delete(notify);
  };
}
export function useProofVersion() {
  return useSyncExternalStore(subscribe, () => version);
}
export function currentProof() {
  return value;
}
export function clearProof() {
  value = null;
}
