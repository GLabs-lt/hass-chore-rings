import { expect, test } from "@playwright/test";

import { getChores, ws } from "../support/ha";

const DASHBOARD = "chores-e2e";

interface LovelaceConfig {
  views: Array<{ sections?: Array<{ cards?: Array<Record<string, unknown>> }> }>;
}

test.beforeAll(async () => {
  // An empty sections dashboard to add cards to.
  const dashboards = await ws<Array<{ url_path: string }>>({ type: "lovelace/dashboards/list" });
  if (!dashboards.some((d) => d.url_path === DASHBOARD))
    await ws({ type: "lovelace/dashboards/create", url_path: DASHBOARD, title: "Chores E2E", mode: "storage", show_in_sidebar: true, require_admin: false });
  await ws({
    type: "lovelace/config/save",
    url_path: DASHBOARD,
    config: { views: [{ title: "Home", path: "home", type: "sections", sections: [{ type: "grid", cards: [] }] }] },
  });
});

test("adds the agenda card from the card picker", async ({ page }) => {
  await page.goto(`/${DASHBOARD}/home?edit=1`);
  await page.getByRole("button", { name: "Add card" }).click();
  await page.getByRole("tab", { name: "By card" }).click();
  await page.getByPlaceholder("Search cards").fill("Chore Rings");
  // The picker renders a live preview of each card, which takes a moment.
  const agenda = page.getByText("Chore Rings: agenda", { exact: true });
  await expect(agenda).toBeVisible({ timeout: 30_000 });
  await expect(page.getByText("Chore Rings: ring", { exact: true })).toBeVisible();
  // Each picker entry is covered by a transparent overlay that takes the click.
  await page.locator(".card").filter({ has: agenda }).locator(".overlay").click();

  // The visual editor opens with a preview of the card.
  await expect(page.getByRole("switch", { name: "Needs attention only" })).toBeVisible();
  await page.getByRole("button", { name: "Save" }).click();
  await page.getByRole("button", { name: "Done" }).click();

  const config = await ws<LovelaceConfig>({ type: "lovelace/config", url_path: DASHBOARD });
  const cards = config.views[0].sections?.[0].cards ?? [];
  expect(cards).toEqual([expect.objectContaining({ type: "custom:chore-rings-agenda-card" })]);

  const card = page.locator("chore-rings-agenda-card");
  await expect(card.getByRole("heading", { name: "Overdue" })).toBeVisible();
  await expect(card.getByText("Take out the trash")).toBeVisible();
  await expect(card.getByRole("button", { name: "Add chore" })).toBeVisible();
});

test("shows a ring card for one chore", async ({ page }) => {
  const litter = (await getChores()).find((c) => c.name === "Clean the litter box")!;
  const config = await ws<LovelaceConfig>({ type: "lovelace/config", url_path: DASHBOARD });
  config.views[0].sections![0].cards!.push({ type: "custom:chore-rings-card", chore_id: litter.chore_id });
  await ws({ type: "lovelace/config/save", url_path: DASHBOARD, config });

  await page.goto(`/${DASHBOARD}/home`);
  const card = page.locator("chore-rings-card");
  await expect(card.getByText("Clean the litter box")).toBeVisible();
  await expect(card.getByText("On track")).toBeVisible();
  await expect(card.getByText(/Last done:\s*Never/)).toBeVisible();
});
