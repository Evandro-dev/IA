/** Cursor pages can overlap when entries move while the user is browsing. */
export function appendPage<T extends { id: string }>(current: T[], page: T[]) {
  const seen = new Set(current.map((item) => item.id));
  const next = current.slice();
  for (const item of page) {
    if (seen.has(item.id)) continue;
    next.push(item);
    seen.add(item.id);
  }
  return next;
}
