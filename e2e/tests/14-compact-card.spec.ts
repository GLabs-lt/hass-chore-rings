import { expect, test, type Page } from "@playwright/test";

import { chore, createChore, isoIn, recreateChore } from "../support/chores";
import { api } from "../support/ha";
import { DASHBOARD, putView, sectionsView } from "../support/dashboard";
import { holdRing, ring, toastUndo } from "../support/ui";

const VIEW = `/${DASHBOARD}/compact`;
const HOURS = "sensor.e2e_heat_pump_running_hours";

/** Set the heat pump's running hours, as a real counter sensor would report them. */
async function runningHours(value: number) {
  await api("POST", `/api/states/${HOURS}`, {
    state: String(value),
    attributes: { unit_of_measurement: "h", state_class: "total_increasing", friendly_name: "Heat pump running hours" },
  });
}

test.beforeAll(async () => {
  const kettle = await createChore({ name: "Descale the kettle", emoji: "☕", due_after: 2, due_unit: "day", start: isoIn(-5) });
  const towels = await recreateChore({ name: "Wash the towels", emoji: "🧺", due_after: 1, due_unit: "week" });
  await runningHours(5000);
  const pump = await recreateChore({
    name: "Service the heat pump",
    emoji: "🔧",
    usage_entity: HOURS,
    usage_limit: 2000,
    usage_mode: "usage_only",
  });
  await runningHours(6240);
  await expect.poll(async () => (await chore("Service the heat pump")).usage).toBe(1240);
  await putView(
    sectionsView(
      "compact",
      [kettle, towels, pump].map((c) => ({ type: "custom:chore-rings-card", chore_id: c.chore_id, compact: true })),
    ),
  );
});

function compactCard(page: Page, name: string) {
  return page.locator("chore-rings-card").filter({ hasText: name });
}

test("the compact ring card is one short row with the name and a one-line status", async ({ page }) => {
  await page.goto(VIEW);
  const kettle = compactCard(page, "Descale the kettle");
  await expect(kettle.getByText(/^Overdue · /)).toBeVisible();
  await expect(kettle.getByText(/Last done/)).toHaveCount(0);
  await expect(compactCard(page, "Wash the towels").getByText(/^(in 7 days|next week)$/)).toBeVisible();
  await expect(compactCard(page, "Service the heat pump").getByText("1,240 / 2,000 h")).toBeVisible();

  // One row of a sections view, with the ring beside the text.
  const box = (await kettle.locator("ha-card").boundingBox())!;
  expect(box.height).toBeLessThanOrEqual(64);
  const ringBox = (await ring(kettle, "Descale the kettle").boundingBox())!;
  const nameBox = (await kettle.getByText("Descale the kettle").boundingBox())!;
  expect(ringBox.width).toBeLessThanOrEqual(48);
  expect(nameBox.x).toBeGreaterThan(ringBox.x + ringBox.width);
});

test("holding the compact ring completes the chore, and Undo takes it back", async ({ page }) => {
  await page.goto(VIEW);
  const card = compactCard(page, "Wash the towels");
  await holdRing(page, ring(card, "Wash the towels"));
  await expect.poll(async () => (await chore("Wash the towels")).last_completed).not.toBeNull();
  await toastUndo(page).click();
  await expect.poll(async () => (await chore("Wash the towels")).last_completed).toBeNull();
});

test("tapping the compact card's name opens the details dialog", async ({ page }) => {
  await page.goto(VIEW);
  const card = compactCard(page, "Service the heat pump");
  await card.getByText("Service the heat pump").click();
  const dialog = card.getByRole("dialog");
  await expect(dialog.getByRole("heading", { name: "Service the heat pump" })).toBeVisible();
  await expect(dialog.getByText("1,240 / 2,000 h · 62%")).toBeVisible();
  expect((await chore("Service the heat pump")).last_completed).toBeNull();
  await dialog.getByRole("button", { name: "Close" }).click();
  await expect(dialog).toBeHidden();
});

test("the card editor switches the ring card between compact and full", async ({ page }) => {
  await page.goto(`${VIEW}?edit=1`);
  // In edit mode an overlay over each card takes the click and opens its editor.
  await page.locator("hui-card-edit-mode").filter({ hasText: "Wash the towels" }).click();
  const compact = page.getByRole("switch", { name: "Compact" });
  await expect(compact).toBeChecked();
  // The drawn thumb covers the input, so click the switch around it.
  await page.locator("ha-switch").filter({ has: compact }).click();
  await expect(compact).not.toBeChecked();
  // The preview shows the full card again.
  await expect(page.locator("chore-rings-card").getByText(/Last done/)).toBeVisible();
  await page.getByRole("button", { name: "Cancel" }).click();
});
