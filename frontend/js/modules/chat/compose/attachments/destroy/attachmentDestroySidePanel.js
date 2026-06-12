import { getSidePanelHost } from '../../../components/SidePanel/SidePanelHost.js';
import { telemetry } from '../../../telemetry/telemetry.js';

export function resolveSidePanelItem({ uidOrId, type, isFile }) {
  if (type === 'image') return null;

  const id = String(uidOrId || '').trim();
  if (!id) return null;

  if (type === 'clip' || !isFile) return { kind: 'clip', id };
  return { kind: 'attachment', id };
}

export async function closeSidePanelItem(item) {
  try {
    if (!item?.id) return;

    const host = getSidePanelHost();
    if (!host || typeof host.closeItem !== 'function') return;

    host.closeItem({ kind: item.kind, id: item.id });

    telemetry.emit?.('attachment.destroy.sidepanel.closed', {
      kind: item.kind,
      id: item.id,
    });
  } catch (error) {
    telemetry.emit?.('attachment.destroy.sidepanel.error', {
      kind: item?.kind,
      id: item?.id,
      error: String(error),
    });
  }
}

export function closeAllSidePanelItems() {
  const host = getSidePanelHost();
  if (host && typeof host.closeAllItems === 'function') {
    host.closeAllItems();
  }
}
