import { expect, test } from "@playwright/test";

import { chore } from "../support/chores";
import { getState, ws } from "../support/ha";
import { openPanel } from "../support/ui";

test.beforeAll(async () => {
  const people = await ws<Array<{ name: string }>>({ type: "person/list" }).then(
    (r) => (r as unknown as { storage: Array<{ name: string }> }).storage,
  );
  for (const name of ["Anna", "Ben"]) {
    if (!people.some((p) => p.name === name)) await ws({ type: "person/create", name });
  }
});

test("a chore shared by two people takes turns after each completion", async ({ page }) => {
  await openPanel(page);
  await page.getByRole("button", { name: "+ Add chore" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByRole("textbox", { name: "Chore" }).fill("Vacuum the stairs");
  await dialog.getByRole("button", { name: "More options" }).click();

  const who = dialog.getByRole("group", { name: "Who does it" });
  await who.getByRole("checkbox", { name: "Anna" }).check();
  // The rotation choice only appears once two people are ticked.
  await expect(dialog.getByRole("combobox", { name: "When several people are ticked" })).toBeHidden();
  await who.getByRole("checkbox", { name: "Ben" }).check();
  await dialog.getByRole("combobox", { name: "When several people are ticked" }).selectOption({ label: "Take turns" });
  await dialog.getByRole("button", { name: "Add chore" }).click();
  await expect(dialog).toBeHidden();

  const created = await chore("Vacuum the stairs");
  expect(created).toMatchObject({ assignees: ["person.anna", "person.ben"], assignee: "person.anna", rotation: "round_robin" });
  await expect(page.locator(".row").filter({ hasText: "Vacuum the stairs" })).toContainText("Anna");
  await expect.poll(async () => (await getState("sensor.anna_chores_due"))?.state).toBe("0");

  // Completing it hands it to the next person.
  await page.getByText("Vacuum the stairs").click();
  await dialog.getByRole("button", { name: "Mark done" }).click();
  await expect.poll(async () => (await chore("Vacuum the stairs")).assignee).toBe("person.ben");
  await expect(dialog.getByRole("combobox", { name: "Reassign" })).toHaveValue("person.ben");
  await expect(dialog.getByText("Take turns")).toBeVisible();

  // Reassigning from the details dialog.
  await dialog.getByRole("combobox", { name: "Reassign" }).selectOption({ label: "Anna" });
  await expect.poll(async () => (await chore("Vacuum the stairs")).assignee).toBe("person.anna");
});

test("the panel filters chores by person", async ({ page }) => {
  await openPanel(page);
  await page.getByRole("combobox", { name: "People" }).selectOption({ label: "Ben" });
  await expect(page.getByText("Vacuum the stairs")).toBeHidden();
  await page.getByRole("combobox", { name: "People" }).selectOption({ label: "Anna" });
  await expect(page.getByText("Vacuum the stairs")).toBeVisible();
  await expect(page.getByText("Clean the litter box")).toBeHidden();
});
