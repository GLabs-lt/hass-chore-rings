import { expect, test, type Page } from "@playwright/test";

import { chore } from "../support/chores";
import { getState } from "../support/ha";
import { holdRing, pressOn, ring, stableCentre, toastUndo } from "../support/ui";

const DASHBOARD = "/chores-e2e/home";

async function openDashboard(page: Page) {
  await page.goto(DASHBOARD);
  await expect(page.locator("chore-rings-card").getByText("Clean the litter box")).toBeVisible();
}

test("holding the ring completes a chore, and Undo takes it back", async ({ page }) => {
  await openDashboard(page);
  const card = page.locator("chore-rings-card");
  await holdRing(page, ring(card, "Clean the litter box"));

  await expect(page.locator("notification-manager").getByText(/Done: Clean the litter box · Due again/).first()).toBeVisible();
  await expect.poll(async () => (await chore("Clean the litter box")).last_completed).not.toBeNull();
  await expect(card.getByText(/Last done:\s*this minute by Test User/)).toBeVisible();

  await toastUndo(page).click();
  await expect.poll(async () => (await chore("Clean the litter box")).last_completed).toBeNull();
  await expect(card.getByText(/Last done:\s*Never/)).toBeVisible();
});

test("a quick tap opens the details dialog instead of completing", async ({ page }) => {
  await openDashboard(page);
  const card = page.locator("chore-rings-card");
  await ring(card, "Clean the litter box").click();
  const dialog = card.getByRole("dialog");
  await expect(dialog.getByRole("heading", { name: "Clean the litter box" })).toBeVisible();
  expect((await chore("Clean the litter box")).last_completed).toBeNull();
  await dialog.getByRole("button", { name: "Close" }).click();
  await expect(dialog).toBeHidden();
});

test("Snooze in the details dialog snoozes the chore", async ({ page }) => {
  await openDashboard(page);
  const card = page.locator("chore-rings-card");
  await ring(card, "Clean the litter box").click();
  const dialog = card.getByRole("dialog");
  await dialog.getByRole("button", { name: "Snooze" }).click();
  await dialog.getByRole("button", { name: "Tomorrow" }).click();

  await expect.poll(async () => (await chore("Clean the litter box")).status).toBe("snoozed");
  const snoozed = await chore("Clean the litter box");
  expect(snoozed.last_completed).toBeNull();
  expect(new Date(String(snoozed.snoozed_until)).getTime()).toBeGreaterThan(Date.now() + 3_600_000);
  await expect.poll(async () => (await getState("sensor.clean_the_litter_box_status"))?.state).toBe("snoozed");
  await dialog.getByRole("button", { name: "Close" }).click();
  // The dialog shows the status too, until it has finished closing.
  await expect(dialog).toBeHidden();
  await expect(card.getByText("Snoozed")).toBeVisible();
});

test("the agenda card completes an overdue chore and moves it out of Overdue", async ({ page }) => {
  await openDashboard(page);
  const agenda = page.locator("chore-rings-agenda-card");
  await expect(agenda.getByRole("heading", { name: "Overdue" })).toBeVisible();
  await holdRing(page, ring(agenda, "Take out the trash"));

  await expect.poll(async () => (await chore("Take out the trash")).status).toBe("on_track");
  await expect(agenda.getByRole("heading", { name: "Overdue" })).toBeHidden();
  await expect.poll(async () => (await getState("binary_sensor.take_out_the_trash_overdue"))?.state).toBe("off");

  // Its details show who did it.
  await ring(agenda, "Take out the trash").click();
  const dialog = agenda.getByRole("dialog");
  await expect(dialog.getByRole("heading", { name: "Take out the trash" })).toBeVisible();
  await expect(dialog.getByText("this minute by Test User")).toBeVisible();
});

test("swiping an agenda row left snoozes the chore", async ({ page }) => {
  await openDashboard(page);
  const agenda = page.locator("chore-rings-agenda-card");
  const row = agenda.locator(".row").filter({ hasText: "Refresh the pet water" });
  // Grab the row right of its centre, on the text rather than the ring.
  const { x, y } = await stableCentre(row, 40);
  await pressOn(page, row, { x, y });
  for (let dx = 10; dx <= 150; dx += 10) await page.mouse.move(x - dx, y);
  await page.mouse.up();

  await expect.poll(async () => (await chore("Refresh the pet water")).status).toBe("snoozed");
});

test("the panel's details dialog marks a chore done", async ({ page }) => {
  await page.goto("/chore-rings");
  await page.getByText("Water the plants").click();
  const dialog = page.getByRole("dialog");
  await dialog.getByRole("button", { name: "Mark done" }).click();
  await expect.poll(async () => (await chore("Water the plants")).last_completed).not.toBeNull();
  await expect(dialog.getByRole("button", { name: "Undo" })).toBeVisible();

  // The History tab lists the completions made in these tests.
  await dialog.getByRole("button", { name: "Close" }).click();
  await page.getByRole("tab", { name: "History" }).click();
  await expect(page.getByText("Water the plants").first()).toBeVisible();
  await expect(page.getByText("Take out the trash").first()).toBeVisible();
});
