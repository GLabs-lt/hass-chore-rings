import { expect, test } from "@playwright/test";

import { callService, getChores, getState } from "../support/ha";
import { localInput, openPanel } from "../support/ui";

async function chore(name: string) {
  const found = (await getChores()).find((c) => c.name === name);
  if (!found) throw new Error(`No chore named ${name}`);
  return found;
}

test("the Chores panel lists the starter chores", async ({ page }) => {
  await page.goto("/");
  await page.locator('ha-sidebar a[href="/chore-rings"]').click();
  await expect(page).toHaveURL(/\/chore-rings/);
  await expect(page.getByRole("tab", { name: "Chores" })).toHaveAttribute("aria-selected", "true");
  await expect(page.getByText("Clean the litter box")).toBeVisible();
  await expect(page.getByText("Refresh the pet water")).toBeVisible();
});

test("adds a repeating chore with an emoji from the picker", async ({ page }) => {
  await openPanel(page);
  await page.getByRole("button", { name: "+ Add chore" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByRole("heading", { name: "Add chore" })).toBeVisible();

  await dialog.getByRole("textbox", { name: "Chore" }).fill("Water the plants");
  await dialog.getByRole("button", { name: "Emoji" }).click();
  await dialog.getByRole("option", { name: "🧽" }).click();
  await expect(dialog.getByRole("button", { name: "Emoji" })).toHaveText("🧽");

  const repeats = dialog.getByRole("checkbox", { name: "Repeats" });
  await expect(repeats).toBeChecked();
  await dialog.getByRole("spinbutton", { name: "How many" }).fill("2");
  await dialog.getByRole("combobox", { name: "How often" }).selectOption({ label: "days" });
  await dialog.getByRole("button", { name: "Add chore" }).click();
  await expect(dialog).toBeHidden();

  await expect(page.getByText("Water the plants")).toBeVisible();
  const created = await chore("Water the plants");
  expect(created).toMatchObject({ emoji: "🧽", type: "interval", status: "on_track" });
  await expect.poll(async () => (await getState("sensor.water_the_plants_status"))?.state).toBe("on_track");
});

test("adds a one-time chore with a typed emoji by unticking Repeats", async ({ page }) => {
  await openPanel(page);
  await page.getByRole("button", { name: "+ Add chore" }).click();
  const dialog = page.getByRole("dialog");

  await dialog.getByRole("textbox", { name: "Chore" }).fill("Renew the passport");
  await dialog.getByRole("button", { name: "Emoji" }).click();
  const custom = dialog.getByRole("textbox", { name: "Or type or paste your own" });
  await custom.fill("🛂");
  await custom.press("Enter");
  // Enter closes the picker, not the form.
  await expect(custom).toBeHidden();
  await expect(dialog).toBeVisible();
  await expect(dialog.getByRole("button", { name: "Emoji" })).toHaveText("🛂");

  await dialog.getByRole("checkbox", { name: "Repeats" }).uncheck();
  await expect(dialog.getByRole("spinbutton", { name: "How many" })).toBeHidden();
  await dialog.getByLabel("Due by").fill(localInput(10, 9));
  await dialog.getByRole("button", { name: "Add chore" }).click();
  await expect(dialog).toBeHidden();

  await expect(page.getByText("Renew the passport")).toBeVisible();
  expect(await chore("Renew the passport")).toMatchObject({ emoji: "🛂", type: "end_date" });
});

test("adds an overdue, important chore through More options", async ({ page }) => {
  await openPanel(page);
  await page.getByRole("button", { name: "+ Add chore" }).click();
  const dialog = page.getByRole("dialog");

  await dialog.getByRole("textbox", { name: "Chore" }).fill("Take out the trash");
  // The emoji is guessed from the name.
  await expect(dialog.getByRole("button", { name: "Emoji" })).toHaveText("🗑️");
  await dialog.getByRole("spinbutton", { name: "How many" }).fill("1");
  await dialog.getByRole("combobox", { name: "How often" }).selectOption({ label: "days" });
  await dialog.getByRole("button", { name: "More options" }).click();
  await dialog.getByLabel("Starts").fill(localInput(-3));
  await dialog.getByRole("checkbox", { name: /Important/ }).check();
  await dialog.getByRole("button", { name: "Add chore" }).click();
  await expect(dialog).toBeHidden();

  expect(await chore("Take out the trash")).toMatchObject({ emoji: "🗑️", status: "overdue", priority: "high" });
  await expect.poll(async () => (await getState("binary_sensor.take_out_the_trash_overdue"))?.state).toBe("on");
  await expect(page.getByRole("button", { name: "Take out the trash: Overdue" })).toBeVisible();
});

test("keeps what is typed in the edit form when another chore changes", async ({ page }) => {
  await openPanel(page);
  await page.getByText("Renew the passport").click();
  const dialog = page.getByRole("dialog");
  await dialog.getByRole("button", { name: "Edit" }).click();
  const name = dialog.getByRole("textbox", { name: "Chore" });
  await name.fill("Renew both passports");

  // The new name of the other chore showing up behind the dialog means the
  // page has the update.
  const other = await chore("Water the plants");
  await callService("chore_rings", "update_chore", { chore_id: other.chore_id, name: "Water all the plants" });
  await expect(page.getByText("Water all the plants")).toBeAttached();
  await expect(name).toHaveValue("Renew both passports");
  await callService("chore_rings", "update_chore", { chore_id: other.chore_id, name: "Water the plants" });

  await dialog.getByRole("button", { name: "Cancel" }).click();
  await dialog.getByRole("button", { name: "Close" }).click();
  await expect(dialog).toBeHidden();
});
