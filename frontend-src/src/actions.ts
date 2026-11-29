/** Calls from the cards to the chore_rings actions, with error toasts. */

import type { HomeAssistant } from "./types";

export function toast(node: HTMLElement, message: string): void {
  node.dispatchEvent(
    new CustomEvent("hass-notification", { detail: { message }, bubbles: true, composed: true }),
  );
}

export async function callChore(
  node: HTMLElement,
  hass: HomeAssistant,
  service: string,
  data: Record<string, unknown>,
): Promise<boolean> {
  try {
    await hass.callService("chore_rings", service, data);
    return true;
  } catch (err) {
    toast(node, (err as { message?: string })?.message ?? String(err));
    return false;
  }
}

/**
 * Replace a just-logged completion with another action (Skip or Snooze from
 * the mini menu): undo first, and only go on when the undo worked, so a
 * failed undo never leaves the chore both completed and skipped or snoozed.
 */
export async function undoThen(
  undoIt: () => Promise<boolean>,
  then: () => Promise<boolean>,
): Promise<boolean> {
  if (!(await undoIt())) return false;
  return then();
}

export const complete = (node: HTMLElement, hass: HomeAssistant, chore_id: string) =>
  callChore(node, hass, "complete", { chore_id, source: "card" });

export const undo = (node: HTMLElement, hass: HomeAssistant, chore_id: string) =>
  callChore(node, hass, "undo", { chore_id });

export const skip = (node: HTMLElement, hass: HomeAssistant, chore_id: string) =>
  callChore(node, hass, "skip", { chore_id });

export const snoozeUntil = (node: HTMLElement, hass: HomeAssistant, chore_id: string, until: Date) =>
  callChore(node, hass, "snooze", { chore_id, until: until.toISOString() });

export const snoozeDefault = (node: HTMLElement, hass: HomeAssistant, chore_id: string) =>
  callChore(node, hass, "snooze", { chore_id });
