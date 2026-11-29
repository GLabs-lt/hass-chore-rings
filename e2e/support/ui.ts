/** UI helpers for the Chore Rings cards and panel. */

import { expect, type Locator, type Page } from "@playwright/test";

/**
 * The centre of an element once it has stopped moving. Dashboards reflow
 * while their cards load, so a point measured too early can miss the
 * element by the time the pointer goes down.
 */
export async function stableCentre(locator: Locator): Promise<{ x: number; y: number }> {
  await locator.scrollIntoViewIfNeeded();
  let last = "";
  for (let i = 0; i < 40; i++) {
    const box = await locator.boundingBox();
    if (!box) throw new Error("Element is not visible");
    const key = JSON.stringify(box);
    if (key === last) return { x: box.x + box.width / 2, y: box.y + box.height / 2 };
    last = key;
    await locator.page().waitForTimeout(150);
  }
  throw new Error("Element kept moving");
}

/** Hold a ring long enough to complete it (the default hold time is 500 ms). */
export async function holdRing(page: Page, ring: Locator, ms = 900): Promise<void> {
  const { x, y } = await stableCentre(ring);
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.waitForTimeout(ms);
  await page.mouse.up();
}

/** The ring of one chore, found by its accessible label "<name>: <status>". */
export function ring(scope: Page | Locator, name: string): Locator {
  return scope.getByRole("button", { name: new RegExp(`^${escape(name)}: `) });
}

/** A `YYYY-MM-DDTHH:mm` value for a datetime-local input, `days` from now. */
export function localInput(days: number, hour?: number): string {
  const d = new Date(Date.now() + days * 86_400_000);
  if (hour !== undefined) d.setHours(hour, 0, 0, 0);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

/** Open the "Chores" sidebar panel and wait for its list. */
export async function openPanel(page: Page): Promise<void> {
  await page.goto("/chore-rings");
  await expect(page.getByRole("tab", { name: "Chores" })).toBeVisible();
  await expect(page.getByText("Loading chores…")).toBeHidden();
}

function escape(text: string): string {
  return text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}
