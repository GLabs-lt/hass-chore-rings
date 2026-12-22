/** Calls from the cards to the chore_rings actions, with error toasts. */

import type { HomeAssistant } from "./types";

/** Extras of Home Assistant's own toast; versions without one ignore it. */
export interface ToastOptions {
  /** Showing a toast with the same id again replaces it. */
  id?: string;
  duration?: number;
  dismissable?: boolean;
  action?: { text: string; action: () => void };
}

/** Show a message in Home Assistant's toast at the bottom of the screen. */
export function toast(node: HTMLElement, message: string, options: ToastOptions = {}): void {
  node.dispatchEvent(
    new CustomEvent("hass-notification", { detail: { message, ...options }, bubbles: true, composed: true }),
  );
}

/** A short vibration in Home Assistant's apps, which listen for this on window. */
export function haptic(kind: "success" | "light"): void {
  window.dispatchEvent(new CustomEvent("haptic", { detail: kind }));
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
