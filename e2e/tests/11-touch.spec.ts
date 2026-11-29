import { devices, expect, test, type Locator, type Page } from "@playwright/test";

import { chore, isoIn, recreateChore } from "../support/chores";
import { DASHBOARD, putView, sectionsView } from "../support/dashboard";
import { ring, stableCentre } from "../support/ui";

// The cards on a phone: real touch events (through the DevTools protocol),
// not a mouse, on a Pixel 7 sized, touch-enabled page.
const { viewport, userAgent, deviceScaleFactor, isMobile, hasTouch } = devices["Pixel 7"];
test.use({ viewport, userAgent, deviceScaleFactor, isMobile, hasTouch });

const VIEW = `/${DASHBOARD}/phone`;

type Point = { x: number; y: number };

/** Press a finger at `from`, move it through `to` in steps, hold, and lift it. */
async function touch(page: Page, from: Point, opts: { to?: Point; holdMs?: number } = {}): Promise<void> {
  const cdp = await page.context().newCDPSession(page);
  const point = (p: Point) => [{ x: Math.round(p.x), y: Math.round(p.y) }];
  await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: point(from) });
  if (opts.to) {
    for (let i = 1; i <= 8; i++) {
      const p = { x: from.x + ((opts.to.x - from.x) * i) / 8, y: from.y + ((opts.to.y - from.y) * i) / 8 };
      await cdp.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: point(p) });
      await page.waitForTimeout(16);
    }
  }
  if (opts.holdMs) await page.waitForTimeout(opts.holdMs);
  await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
  await cdp.detach();
}

const centre = stableCentre;

/** The agenda row of a chore: grab it by its name, away from the ring. */
function agendaRow(page: Page, name: string): Locator {
  return page.locator("chore-rings-agenda-card .row-wrap").filter({ hasText: name });
}

test.beforeAll(async () => {
  for (const name of ["Sweep the porch", "Polish the shoes", "Iron the shirts"]) {
    await recreateChore({ name, due_after: 3, due_unit: "day", start: isoIn(-4) });
  }
  await putView(
    sectionsView("phone", [
      { type: "custom:chore-rings-card", chore_id: (await chore("Sweep the porch")).chore_id },
      { type: "custom:chore-rings-agenda-card" },
    ]),
  );
});

test("a tap on a ring opens its details", async ({ page }) => {
  await page.goto(VIEW);
  const card = page.locator("chore-rings-card");
  await touch(page, await centre(ring(card, "Sweep the porch")));
  const dialog = card.getByRole("dialog");
  await expect(dialog.getByRole("heading", { name: "Sweep the porch" })).toBeVisible();
  expect((await chore("Sweep the porch")).last_completed).toBeNull();
});

test("holding a finger on a ring completes the chore", async ({ page }) => {
  await page.goto(VIEW);
  const card = page.locator("chore-rings-card");
  await touch(page, await centre(ring(card, "Sweep the porch")), { holdMs: 900 });
  await expect(card.getByRole("menu").getByRole("menuitem", { name: "Undo" })).toBeVisible();
  await expect.poll(async () => (await chore("Sweep the porch")).status).toBe("on_track");
});

test("a finger that slides off the ring cancels the hold", async ({ page }) => {
  await page.goto(VIEW);
  const card = page.locator("chore-rings-card");
  const before = (await chore("Sweep the porch")).last_completed;
  const at = await centre(ring(card, "Sweep the porch"));
  await touch(page, at, { to: { x: at.x + 60, y: at.y }, holdMs: 900 });
  await page.waitForTimeout(500);
  expect((await chore("Sweep the porch")).last_completed).toBe(before);
});

test("swiping an agenda row right completes the chore", async ({ page }) => {
  await page.goto(VIEW);
  const row = agendaRow(page, "Polish the shoes");
  const name = await centre(row.getByText("Polish the shoes"));
  await touch(page, name, { to: { x: name.x + 160, y: name.y } });
  await expect.poll(async () => (await chore("Polish the shoes")).status).toBe("on_track");
  expect((await chore("Polish the shoes")).last_completed_by).toBe("person.test_user");
});

test("a vertical drag over an agenda row scrolls instead of acting", async ({ page }) => {
  await page.goto(VIEW);
  const row = agendaRow(page, "Iron the shirts");
  const name = await centre(row.getByText("Iron the shirts"));
  await touch(page, name, { to: { x: name.x + 20, y: name.y - 150 } });
  await page.waitForTimeout(500);
  const after = await chore("Iron the shirts");
  expect(after.status).toBe("overdue");
  expect(after.last_completed).toBeNull();
  await expect(page.getByRole("dialog")).toHaveCount(0);
});
