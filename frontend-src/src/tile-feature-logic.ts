/** Pure helpers for the tile card feature, kept apart for unit tests. */

import type { Chore } from "./types";

/** Find the chore behind an entity: its status sensor, or any entity with a chore_id. */
export function choreForEntity(
  chores: Chore[],
  entityId: string | undefined,
  attributes?: Record<string, unknown>,
): Chore | undefined {
  if (!entityId) return undefined;
  const id = attributes?.chore_id;
  return chores.find((c) => c.entity_id === entityId || (typeof id === "string" && c.chore_id === id));
}
