/** Chore lookups and setup over the integration's own actions. */

import { callService, getChores } from "./ha";

export type ChoreInfo = Record<string, unknown> & { chore_id: string; name: string };

/** The chore with this name, as `chore_rings.get_chores` describes it. */
export async function chore(name: string): Promise<ChoreInfo> {
  const found = (await getChores()).find((c) => c.name === name);
  if (!found) throw new Error(`No chore named ${name}`);
  return found as ChoreInfo;
}

/**
 * Create a chore with `chore_rings.create_chore` and return it. A chore with
 * the same name is reused, so specs can rerun against a kept instance
 * (E2E_REUSE) without piling up duplicates.
 */
export async function createChore(data: Record<string, unknown>): Promise<ChoreInfo> {
  const existing = (await getChores()).find((c) => c.name === data.name);
  if (existing) return existing as ChoreInfo;
  await callService("chore_rings", "create_chore", data);
  return chore(String(data.name));
}

/** An ISO time `days` from now (negative for the past). */
export function isoIn(days: number): string {
  return new Date(Date.now() + days * 86_400_000).toISOString();
}

/** Delete any chore with this name, then create it afresh. */
export async function recreateChore(data: Record<string, unknown>): Promise<ChoreInfo> {
  for (const c of await getChores()) {
    if (c.name === data.name) await callService("chore_rings", "delete_chore", { chore_id: c.chore_id });
  }
  return createChore(data);
}
