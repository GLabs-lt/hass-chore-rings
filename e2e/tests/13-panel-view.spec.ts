import { expect, test } from "@playwright/test";

import { chore } from "../support/chores";
import { holdRing, openPanel, ring } from "../support/ui";

test("the panel switches between list and rings, and remembers the choice", async ({ page }) => {
  await openPanel(page);
  const panel = page.locator("chore-rings-panel");
  const list = page.getByRole("button", { name: "List", exact: true });
  const rings = page.getByRole("button", { name: "Rings", exact: true });

  // The list is the default: rows with a status badge.
  await expect(list).toHaveAttribute("aria-pressed", "true");
  await expect(panel.locator(".row").first()).toBeVisible();
  await expect(panel.locator(".tile")).toHaveCount(0);

  // Rings: the grid card's tiles, grouped by area.
  await rings.click();
  await expect(rings).toHaveAttribute("aria-pressed", "true");
  await expect(panel.locator(".row")).toHaveCount(0);
  const tile = panel.locator(".tile").filter({ hasText: "Clean the litter box" });
  await expect(tile).toBeVisible();
  await expect(panel.getByRole("heading", { name: "No area" })).toBeVisible();

  // Filters still apply.
  await page.getByRole("searchbox", { name: "Search chores" }).fill("litter");
  await expect(panel.locator(".tile")).toHaveCount(1);
  await page.getByRole("searchbox", { name: "Search chores" }).fill("");

  // The choice survives a reload in this browser.
  await page.reload();
  await expect(page.getByText("Loading chores…")).toBeHidden();
  await expect(page.getByRole("button", { name: "Rings", exact: true })).toHaveAttribute("aria-pressed", "true");
  await expect(panel.locator(".tile").first()).toBeVisible();

  // Back to the list.
  await page.getByRole("button", { name: "List", exact: true }).click();
  await expect(panel.locator(".row").first()).toBeVisible();
  await page.reload();
  await expect(page.getByRole("button", { name: "List", exact: true })).toHaveAttribute("aria-pressed", "true");
});

test("a ring in the rings view opens details on tap and completes on hold", async ({ page }) => {
  await openPanel(page);
  await page.getByRole("button", { name: "Rings", exact: true }).click();
  const panel = page.locator("chore-rings-panel");
  const before = (await chore("Refresh the pet water")).last_completed;

  await ring(panel.locator(".tile"), "Refresh the pet water").click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByRole("heading", { name: "Refresh the pet water" })).toBeVisible();
  await dialog.getByRole("button", { name: "Close" }).click();
  await expect(dialog).toBeHidden();

  await holdRing(page, ring(panel.locator(".tile"), "Refresh the pet water"));
  await expect.poll(async () => (await chore("Refresh the pet water")).last_completed).not.toBe(before);
  await panel.getByRole("menuitem", { name: "Undo" }).click();
  await expect.poll(async () => (await chore("Refresh the pet water")).last_completed).toBe(before);
});
