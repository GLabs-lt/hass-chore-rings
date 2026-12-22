/**
 * One shared subscription to `chore_rings/subscribe` per connection. Every
 * card on a dashboard reads from it, so the server sends each change once.
 *
 * Subscribing fails while the integration isn't loaded, such as when a
 * dashboard opens during Home Assistant's startup, so it is tried again for as
 * long as a card is listening.
 */

import type { HomeAssistant, Snapshot } from "./types";

type Listener = (snapshot: Snapshot | undefined, error?: string) => void;

interface Entry {
  listeners: Set<Listener>;
  snapshot?: Snapshot;
  error?: string;
  unsubscribe?: Promise<() => Promise<void>>;
  retry?: ReturnType<typeof setTimeout>;
}

/** Wait this long after a failed attempt, doubling up to the maximum. */
export const RETRY_MS = 5_000;
export const RETRY_MAX_MS = 60_000;

const entries = new WeakMap<object, Entry>();

function connect(connection: HomeAssistant["connection"], entry: Entry, retryMs = RETRY_MS): void {
  entry.retry = undefined;
  entry.unsubscribe = connection.subscribeMessage<Snapshot>(
    (snapshot) => {
      entry.snapshot = snapshot;
      entry.error = undefined;
      entry.listeners.forEach((l) => l(snapshot));
    },
    { type: "chore_rings/subscribe" },
  );
  entry.unsubscribe.catch((err: { code?: string } | undefined) => {
    entry.error = err?.code ?? "error";
    entry.listeners.forEach((l) => l(undefined, entry.error));
    if (entry.listeners.size) {
      entry.retry = setTimeout(() => connect(connection, entry, Math.min(retryMs * 2, RETRY_MAX_MS)), retryMs);
    }
  });
}

export function subscribeChores(hass: HomeAssistant, listener: Listener): () => void {
  const key = hass.connection as object;
  const entry: Entry = entries.get(key) ?? { listeners: new Set() };
  entry.listeners.add(listener);
  if (!entries.has(key)) {
    entries.set(key, entry);
    connect(hass.connection, entry);
  }
  if (entry.snapshot || entry.error) listener(entry.snapshot, entry.error);
  return () => {
    if (!entry.listeners.delete(listener) || entry.listeners.size) return;
    entries.delete(key);
    clearTimeout(entry.retry);
    entry.unsubscribe?.then((unsub) => unsub()).catch(() => undefined);
  };
}
