import { expect, test } from "@playwright/test";

import { chore, recreateChore } from "../support/chores";
import { api, callService, getState } from "../support/ha";
import { openPanel } from "../support/ui";

const FAN = "sensor.recuperator_fan_running_hours";

/** Set the fan's running hours, as a real counter sensor would report them. */
async function runningHours(value: number | string) {
  await api("POST", `/api/states/${FAN}`, {
    state: String(value),
    attributes: {
      unit_of_measurement: "h",
      state_class: "total_increasing",
      friendly_name: "Recuperator fan running hours",
    },
  });
}

test("adds a chore that is due after 2000 running hours or 6 months", async ({ page }) => {
  await runningHours(10000);
  await openPanel(page);
  await page.getByRole("button", { name: "+ Add chore" }).click();
  const dialog = page.getByRole("dialog");

  await dialog.getByRole("textbox", { name: "Chore" }).fill("Replace the recuperator filter");
  await dialog.getByRole("spinbutton", { name: "How many" }).fill("6");
  await dialog.getByRole("combobox", { name: "How often" }).selectOption({ label: "months" });
  await dialog.getByRole("button", { name: "More options" }).click();
  await dialog
    .getByRole("combobox", { name: "Also due after use" })
    .selectOption({ label: "Recuperator fan running hours (h)" });
  await dialog.getByRole("spinbutton", { name: "Usage limit" }).fill("2000");
  await expect(dialog.getByRole("checkbox", { name: /Only by use/ })).not.toBeChecked();
  await dialog.getByRole("button", { name: "Add chore" }).click();
  await expect(dialog).toBeHidden();

  const created = await chore("Replace the recuperator filter");
  expect(created).toMatchObject({
    usage_entity: FAN,
    usage_limit: 2000,
    usage_mode: "whichever_first",
    usage: 0,
    status: "on_track",
  });
  expect(created.next_due).not.toBeNull();
});

test("running hours fill the ring and make the chore due at the limit", async ({ page }) => {
  await openPanel(page);
  await runningHours(11700);
  await expect.poll(async () => (await chore("Replace the recuperator filter")).status).toBe("due_soon");
  await expect.poll(async () => (await chore("Replace the recuperator filter")).progress).toBe(85);

  // The sensor dropping out keeps the count; the hours come back with it.
  await runningHours("unavailable");
  await runningHours(12100);
  await expect.poll(async () => (await chore("Replace the recuperator filter")).usage).toBe(2100);
  await expect.poll(async () => (await getState("sensor.replace_the_recuperator_filter_status"))?.state).toBe(
    "overdue",
  );

  await page.getByText("Replace the recuperator filter").click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByText("2,100 / 2,000 h · 105%")).toBeVisible();
  await dialog.getByRole("button", { name: "Mark done" }).click();
  await expect
    .poll(async () => (await chore("Replace the recuperator filter")).status)
    .toBe("on_track");
  const done = await chore("Replace the recuperator filter");
  expect(done.usage).toBe(0);
});

test("a usage-only chore shows its use instead of a date", async ({ page }) => {
  await runningHours(12100);
  await recreateChore({
    name: "Clean the recuperator heat exchanger",
    usage_entity: FAN,
    usage_limit: 500,
    usage_mode: "usage_only",
  });
  await runningHours(12200);
  await expect.poll(async () => (await chore("Clean the recuperator heat exchanger")).usage).toBe(100);
  expect((await chore("Clean the recuperator heat exchanger")).next_due).toBeNull();
  await expect.poll(async () => (await getState("sensor.clean_the_recuperator_heat_exchanger_next_due"))?.state).toBe(
    "unknown",
  );

  await openPanel(page);
  await expect(page.getByText("100 / 500 h")).toBeVisible();
});

test("an automation can mark a chore due with chore_rings.mark_due", async () => {
  const laundry = await recreateChore({ name: "Hang the laundry", due_after: 1, due_unit: "week", grace_period: "02:00:00" });
  expect(laundry.status).toBe("on_track");
  await callService("chore_rings", "mark_due", { chore_id: laundry.chore_id });
  await expect.poll(async () => (await chore("Hang the laundry")).status).toBe("due");
  await expect.poll(async () => (await getState("sensor.hang_the_laundry_status"))?.attributes.marked_due_at).toBeTruthy();
});
