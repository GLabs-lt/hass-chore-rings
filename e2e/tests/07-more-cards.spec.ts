import { expect, test } from "@playwright/test";

import { chore, createChore, isoIn, recreateChore } from "../support/chores";
import { callService, getChores, getState } from "../support/ha";
import { DASHBOARD, putView, sectionsView } from "../support/dashboard";
import { holdRing, ring, toastUndo } from "../support/ui";

const VIEW = `/${DASHBOARD}/more`;

test.beforeAll(async () => {
  // One overdue chore, so the summary and tile have something to act on.
  await createChore({ name: "Descale the kettle", emoji: "☕", due_after: 2, due_unit: "day", start: isoIn(-5) });
  await putView(
    sectionsView("more", [
      { type: "custom:chore-rings-summary-card" },
      { type: "custom:chore-rings-grid-card", title: "All chores" },
      { type: "custom:chore-rings-person-card", person_entity: "person.anna" },
      { type: "custom:chore-rings-person-card", person_entity: "person.ben" },
      { type: "custom:chore-rings-history-card", title: "Recently done" },
      {
        type: "tile",
        entity: "sensor.descale_the_kettle_status",
        features: [{ type: "custom:chore-rings-complete" }],
      },
    ]),
  );
});

test("the summary card shows the household score and opens a bucket", async ({ page }) => {
  await page.goto(VIEW);
  const card = page.locator("chore-rings-summary-card");
  const score = (await getState("sensor.chore_rings_score"))!.state;
  await expect(card.getByText(`${score}%`)).toBeVisible();

  const overdue = (await getChores()).filter((c) => c.status === "overdue").map((c) => c.name);
  expect(overdue).toContain("Descale the kettle");
  const chip = card.getByRole("button", { name: `${overdue.length} overdue` });
  await expect(chip).toBeEnabled();
  await chip.click();
  await expect(chip).toHaveAttribute("aria-expanded", "true");
  await expect(card.getByText("Descale the kettle")).toBeVisible();
  await expect(card.getByRole("button", { name: /due today$/ })).toBeVisible();
});

test("the grid card groups by area and completes from a hold, with Undo reachable", async ({ page }) => {
  await page.goto(VIEW);
  const card = page.locator("chore-rings-grid-card");
  await expect(card.getByText("All chores")).toBeVisible();
  await expect(card.getByRole("heading", { name: "No area" })).toBeVisible();
  await holdRing(page, ring(card, "Flea and tick treatment"));
  await expect.poll(async () => (await chore("Flea and tick treatment")).last_completed).not.toBeNull();
  await toastUndo(page).click();
  await expect.poll(async () => (await chore("Flea and tick treatment")).last_completed).toBeNull();
});

test("Undo stays available when completing removes the chore from its card", async ({ page }) => {
  await recreateChore({ name: "Dust the shelves", emoji: "🪶", due_after: 7, due_unit: "day", start: isoIn(-9) });
  await putView(sectionsView("attention", [{ type: "custom:chore-rings-grid-card", hide_on_track: true }]));
  await page.goto("/chores-e2e/attention");
  const shelves = ring(page.locator("chore-rings-grid-card"), "Dust the shelves");
  await holdRing(page, shelves);
  await expect(shelves).toBeHidden();
  await toastUndo(page).click();
  await expect(shelves).toBeVisible();
  expect((await chore("Dust the shelves")).last_completed).toBeNull();
  await callService("chore_rings", "delete_chore", { chore_id: (await chore("Dust the shelves")).chore_id });
});

test("the person cards show each person's chores", async ({ page }) => {
  await page.goto(VIEW);
  const anna = page.locator("chore-rings-person-card").filter({ hasText: "Anna" });
  const ben = page.locator("chore-rings-person-card").filter({ hasText: "Ben" });
  await expect(anna.getByText("Vacuum the stairs")).toBeVisible();
  await expect(anna.getByText(/to do/)).toBeVisible();
  await expect(ben.getByText("Nothing assigned")).toBeVisible();
});

test("the history card lists today's completions with who did them", async ({ page }) => {
  await page.goto(VIEW);
  const card = page.locator("chore-rings-history-card");
  await expect(card.getByText("Recently done")).toBeVisible();
  await expect(card.getByRole("heading", { name: "Today" })).toBeVisible();
  await expect(card.getByText("Test User Take out the trash")).toBeVisible();
  await expect(card.getByText("Test User Vacuum the stairs")).toBeVisible();
});

test("the tile card feature completes a chore and offers Undo", async ({ page }) => {
  await page.goto(VIEW);
  const feature = page.locator("chore-rings-complete");
  await expect(feature.getByRole("img", { name: "Descale the kettle: Overdue" })).toBeVisible();
  await feature.getByRole("button", { name: "Mark done" }).click();
  await expect.poll(async () => (await chore("Descale the kettle")).status).toBe("on_track");
  await expect(feature.getByRole("button", { name: "Undo" })).toBeVisible();

  await feature.getByRole("button", { name: "Undo" }).click();
  await expect.poll(async () => (await chore("Descale the kettle")).status).toBe("overdue");
  await expect(feature.getByRole("button", { name: "Mark done" })).toBeVisible();
});
