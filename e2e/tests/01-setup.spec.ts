import { expect, test } from "@playwright/test";

import { getChores, getState, waitFor } from "../support/ha";

test("adds the integration through the config flow, with a starter pack", async ({ page }) => {
  await page.goto("/config/integrations/dashboard");
  await page.getByRole("button", { name: "Add integration" }).click();
  await page.getByPlaceholder("Search all brands and integrations").fill("Chore Rings");
  await page.getByRole("button", { name: "Chore Rings" }).click();

  // The flow's fields are slotted into HA's dialog, so they are found from
  // the page rather than inside the dialog element.
  const flow = page;
  await flow.getByRole("textbox", { name: /Household name/ }).fill("E2E Home");
  // The drawn box covers the input, so click the label.
  await flow.getByText("Pets", { exact: true }).click();
  await expect(flow.getByRole("checkbox", { name: "Pets" })).toBeChecked();
  await flow.getByRole("button", { name: "Submit" }).click();

  await flow.getByRole("button", { name: "Skip and finish" }).click();
  await expect(page.getByRole("alertdialog")).toBeHidden();

  const chores = await waitFor(async () => {
    const list = await getChores();
    return list.length ? list : undefined;
  }, "the Pets starter chores");
  expect(chores.map((c) => c.name)).toContain("Clean the litter box");
  // Home Assistant puts the device name in front of the entity name, "Chores".
  await expect
    .poll(async () => (await getState("todo.chore_rings"))?.attributes.friendly_name)
    .toBe("Chore Rings Chores");
  await expect.poll(async () => (await getState("sensor.clean_the_litter_box_status"))?.state).toBe("on_track");

  // The integration adds the "Chores" sidebar panel.
  await expect(page.locator('ha-sidebar a[href="/chore-rings"]')).toBeVisible();
});
