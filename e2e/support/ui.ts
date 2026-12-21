/** UI helpers for the Chore Rings cards and panel. */

import { expect, type Locator, type Page } from "@playwright/test";

/**
 * A point on an element that a press would really land on, once the element
 * has stopped moving. Dashboards reflow while their cards load, and Home
 * Assistant can move a card again after waiting on the server, so a box that
 * looks still for a moment is not enough: the box must stay the same across
 * several samples, and the topmost element at the point must be the element
 * itself (or inside it).
 *
 * `dx` shifts the point right of the centre.
 */
export async function stableCentre(locator: Locator, dx = 0): Promise<{ x: number; y: number }> {
  await locator.scrollIntoViewIfNeeded();
  const page = locator.page();
  const deadline = Date.now() + 10_000;
  let last = "";
  let still = 0;
  while (Date.now() < deadline) {
    const box = await locator.boundingBox();
    if (!box) throw new Error("Element is not visible");
    const key = JSON.stringify(box);
    still = key === last ? still + 1 : 0;
    last = key;
    const point = { x: box.x + box.width / 2 + dx, y: box.y + box.height / 2 };
    if (still >= STILL_SAMPLES && (await hits(locator, point))) return point;
    await page.waitForTimeout(100);
  }
  throw new Error(`Element kept moving or stayed covered: ${last}`);
}

/** Samples (100 ms apart) the box must stay the same for, after the first. */
const STILL_SAMPLES = 3;

/** Whether the topmost element at `point` is the element or inside it, through shadow roots. */
function hits(locator: Locator, point: { x: number; y: number }): Promise<boolean> {
  return locator.evaluate((el, { x, y }) => {
    let hit = document.elementFromPoint(x, y);
    while (hit?.shadowRoot) {
      const inner = hit.shadowRoot.elementFromPoint(x, y);
      if (!inner || inner === hit) break;
      hit = inner;
    }
    for (let node: Node | null = hit; node; node = node instanceof ShadowRoot ? node.host : node.parentNode) {
      if (node === el) return true;
    }
    return false;
  }, point);
}

/**
 * Put the mouse button down at `point` and check that the press reached
 * `target`, so a missed press fails here, by name, rather than as a toast or
 * state change that never comes.
 */
export async function pressOn(page: Page, target: Locator, point: { x: number; y: number }): Promise<void> {
  // Flags live on window: the element can re-render once it reacts.
  await target.evaluate((el) => {
    const flags = window as unknown as E2EFlags;
    flags.e2ePressed = false;
    el.addEventListener("pointerdown", () => (flags.e2ePressed = true), { once: true });
  });
  await page.mouse.move(point.x, point.y);
  await page.mouse.down();
  await expect
    .poll(() => page.evaluate(() => (window as unknown as E2EFlags).e2ePressed), {
      message: "the press did not reach the element (it moved, or something covered it)",
      timeout: 2_000,
    })
    .toBe(true);
}

interface E2EFlags {
  e2ePressed?: boolean;
  e2eCompleted?: boolean;
}

/**
 * Hold a ring until it completes the chore, the way a person holds it until
 * the inner ring fills, then let go. Waiting for the completion instead of a
 * fixed time keeps a busy runner from releasing before the hold finishes.
 */
export async function holdRing(page: Page, ring: Locator): Promise<void> {
  const point = await stableCentre(ring);
  // The ring element dispatches ring-complete from its host, outside the
  // shadow root the role="button" element lives in.
  await ring.evaluate((el) => {
    const host = (el.getRootNode() as ShadowRoot).host ?? el;
    const flags = window as unknown as E2EFlags;
    flags.e2eCompleted = false;
    host.addEventListener("ring-complete", () => (flags.e2eCompleted = true), { once: true });
  });
  await pressOn(page, ring, point);
  try {
    await expect
      .poll(() => page.evaluate(() => (window as unknown as E2EFlags).e2eCompleted), {
        message: "holding the ring did not complete the chore",
        timeout: 5_000,
      })
      .toBe(true);
  } finally {
    await page.mouse.up();
  }
}

/** The ring of one chore, found by its accessible label "<name>: <status>". */
export function ring(scope: Page | Locator, name: string): Locator {
  return scope.getByRole("button", { name: new RegExp(`^${escape(name)}: `) });
}

/** The Undo button in Home Assistant's toast, shown after a completion. */
export function toastUndo(page: Page): Locator {
  return page.locator("notification-manager").getByRole("button", { name: "Undo" });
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
