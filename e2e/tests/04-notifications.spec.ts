import { expect, test } from "@playwright/test";

import { getState, notifications } from "../support/ha";

test("sets who gets notified in the options flow", async ({ page }) => {
  await page.goto("/config/integrations/integration/chore_rings");
  await page.getByRole("button", { name: "Configure" }).click();
  // The flow's own content lives in its dialog; the sidebar has a
  // "Notifications" item too.
  const flow = page.locator("dialog-data-entry-flow");
  await flow.getByText("Notifications", { exact: true }).click();

  await page.getByText("Select an entity").first().click();
  const options = page.getByRole("dialog", { name: "Select option" });
  await options.getByPlaceholder("Search").fill("E2E phone");
  await options.getByText("E2E phone").first().click();
  await expect(flow.getByText("E2E phone").first()).toBeVisible();
  await page.getByRole("button", { name: "Submit" }).click();
  await expect(page.getByText("Options successfully saved.")).toBeVisible();
  await page.getByRole("button", { name: "Finish" }).click();
  await expect(page.getByRole("alertdialog")).toBeHidden();
});

test("an overdue chore notifies the mock phone once its notifications are on", async ({ page }) => {
  expect(await notifications()).toEqual([]);

  // Turn on the chore's notification switch: find it with the entity search
  // ("e"), then flip it in its more-info dialog.
  await page.goto("/chore-rings");
  await expect(page.getByRole("tab", { name: "Chores" })).toBeVisible();
  await page.keyboard.press("e");
  await page.getByRole("textbox").last().fill("Take out the trash notifications");
  await page.keyboard.press("Enter");
  await page.getByRole("switch").last().click();
  await expect.poll(async () => (await getState("switch.take_out_the_trash_notifications"))?.state).toBe("on");

  // Important chores skip quiet hours, so this goes out whatever time CI runs.
  await expect
    .poll(async () => (await notifications("notify.e2e_phone")).map((m) => m.message), { timeout: 15_000 })
    .toEqual([expect.stringMatching(/^Take out the trash is \d+ days? overdue$/)]);
});
