import { expect, test } from "@playwright/test";

import { chore, isoIn, recreateChore } from "../support/chores";
import { HA_URL, callService, getChores, getState, notifications, waitFor } from "../support/ha";
import { openPanel } from "../support/ui";

// Restart Home Assistant (scripts/start-ha.sh starts it again, as a
// supervisor would) and check that chores, history, snoozes and the
// "already notified" record survive, and that timers are armed again.
const PHONE = "notify.mobile_app_e2e_phone";

const STABLE = ["chore_id", "name", "next_due", "last_completed", "last_completed_by", "assignees", "assignee", "streak"];

function stable(chores: Array<Record<string, unknown>>, skip: string): unknown[] {
  return chores
    .filter((c) => c.name !== skip)
    .map((c) => Object.fromEntries(STABLE.map((k) => [k, c[k]])))
    .sort((a, b) => String(a.chore_id).localeCompare(String(b.chore_id)));
}

async function historyCount(name: string): Promise<number> {
  const { chore_id } = await chore(name);
  const res = (await callService("chore_rings", "get_history", { chore_id }, true)) as {
    service_response: { completions: unknown[] };
  };
  return res.service_response.completions.length;
}

async function isUp(): Promise<boolean> {
  try {
    return (await fetch(`${HA_URL}/manifest.json`)).ok;
  } catch {
    return false;
  }
}

test("chores, history, snoozes and sent reminders survive a restart", async ({ page }) => {
  test.setTimeout(150_000);
  await recreateChore({
    name: "Clean the windows",
    due_after: 7,
    due_unit: "day",
    start: isoIn(-8),
    notifications: { enabled: true, targets: [PHONE] },
  });
  await expect.poll(async () => (await notifications(PHONE)).filter((m) => m.title === "Clean the windows").length).toBe(1);

  // A short snooze, so the restarted instance has to arm its timer again.
  await recreateChore({ name: "Air the duvets", due_after: 7, due_unit: "day", start: isoIn(-8) });
  await callService("chore_rings", "snooze", { chore_id: (await chore("Air the duvets")).chore_id, duration: "00:01:00" });
  expect((await chore("Air the duvets")).status).toBe("snoozed");

  const before = stable(await getChores(), "Air the duvets");
  const fridgeHistory = await historyCount("Wipe the fridge");
  expect(fridgeHistory).toBeGreaterThan(0);

  await callService("homeassistant", "restart").catch(() => undefined);
  await waitFor(async () => !(await isUp()), "Home Assistant to stop", 60_000);
  await waitFor(isUp, "Home Assistant to start again", 90_000);
  await waitFor(async () => (await getChores()).length > 0, "chores to load", 30_000);

  expect(stable(await getChores(), "Air the duvets")).toEqual(before);
  expect(await historyCount("Wipe the fridge")).toBe(fridgeHistory);
  expect((await chore("Air the duvets")).status).toBe("snoozed");

  // The phone mock starts empty after a restart; a chore that was already
  // reminded this cycle must not be reminded again.
  await page.waitForTimeout(5_000);
  expect((await notifications(PHONE)).map((m) => m.title)).not.toContain("Clean the windows");

  // The snooze timer was armed again: the entity (which only changes when a
  // timer fires) turns overdue when the snooze ends.
  await expect
    .poll(async () => (await getState("sensor.air_the_duvets_status"))?.state, { timeout: 70_000 })
    .toBe("overdue");

  // The browser session survives too, and the panel shows the chores.
  await openPanel(page);
  await expect(page.getByText("Clean the windows").first()).toBeVisible();
});
