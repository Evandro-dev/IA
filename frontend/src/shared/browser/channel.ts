/** Some privacy modes disable cross-tab messaging. The server remains authoritative. */
export function openChannel(name: string): BroadcastChannel | null {
  try {
    return new BroadcastChannel(name);
  } catch {
    return null;
  }
}
