/**
 * One shared subscription to `chore_rings/subscribe` per connection. Every
 * card on a dashboard reads from it, so the server sends each change once.
 */

import type { HomeAssistant, Snapshot } from "./types";

type Listener = (snapshot: Snapshot | undefined, error?: string) => void;

interface Entry {
  listeners: Set<Listener>;
  snapshot?: Snapshot;
  error?: string;
  unsubscribe?: Promise<() => Promise<void>>;
}

const entries = new WeakMap<object, Entry>();

export function subscribeChores(hass: HomeAssistant, listener: Listener): () => void {
  const key = hass.connection as object;
  let entry = entries.get(key);
  if (!entry) {
    const created: Entry = { listeners: new Set() };
    entry = created;
    entries.set(key, created);
    created.unsubscribe = hass.connection.subscribeMessage<Snapshot>(
      (snapshot) => {
        created.snapshot = snapshot;
        created.error = undefined;
        created.listeners.forEach((l) => l(snapshot));
      },
      { type: "chore_rings/subscribe" },
    );
    created.unsubscribe.catch((err: { code?: string; message?: string }) => {
      created.error = err?.code ?? "error";
      created.listeners.forEach((l) => l(undefined, created.error));
      entries.delete(key);
    });
  }
  const current = entry;
  current.listeners.add(listener);
  if (current.snapshot || current.error) listener(current.snapshot, current.error);
  return () => {
    current.listeners.delete(listener);
    if (current.listeners.size === 0) {
      entries.delete(key);
      current.unsubscribe?.then((unsub) => unsub()).catch(() => undefined);
    }
  };
}
