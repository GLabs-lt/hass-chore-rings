import { expect, test } from "@playwright/test";

import { chore, createChore, isoIn } from "../support/chores";
import { fireEvent, notifications, setNotificationOptions, type Sent } from "../support/ha";

// Chore Rings sends a Companion app phone (here `notify.mobile_app_e2e_phone`,
// a notify action named like one) its buttons, and acts on the
// `mobile_app_notification_action` event the app fires when one is tapped.
const PHONE = "notify.mobile_app_e2e_phone";
const NAMES = ["Wipe the fridge", "Defrost the freezer", "Clean the oven", "Dust the shelves"];

async function phoneMessageFor(name: string): Promise<Sent> {
  let found: Sent | undefined;
  await expect
    .poll(async () => {
      found = (await notifications(PHONE)).find((m) => m.title === name && m.message !== "clear_notification");
      return found !== undefined;
    })
    .toBe(true);
  return found!;
}

async function tap(button: string, name: string): Promise<void> {
  const { chore_id } = await chore(name);
  await fireEvent("mobile_app_notification_action", { action: `CHORE_RINGS_${button}_${chore_id}` });
}

test.beforeAll(async () => {
  // Quiet hours off (start == end), so these go out whatever time it is.
  await setNotificationOptions({ quiet_start: "00:00:00", quiet_end: "00:00:00", default_targets: ["notify.e2e_phone"] });
  for (const name of NAMES) {
    await createChore({
      name,
      due_after: 7,
      due_unit: "day",
      start: isoIn(-9),
      notifications: { enabled: true, targets: [PHONE] },
    });
  }
  await createChore({
    name: "Book the boiler service",
    repeats: false,
    due_after: 2,
    due_unit: "day",
    start: isoIn(-3),
    notifications: { enabled: true, targets: [PHONE] },
  });
});

test("an overdue chore reaches the phone with its buttons and tag", async () => {
  const { chore_id } = await chore("Wipe the fridge");
  const sent = await phoneMessageFor("Wipe the fridge");
  expect(sent.message).toMatch(/^Wipe the fridge is \d+ days overdue$/);
  expect(sent.data).toMatchObject({ tag: chore_id, group: "chore_rings" });
  expect(sent.data?.actions).toEqual([
    { action: `CHORE_RINGS_DONE_${chore_id}`, title: "Done" },
    { action: `CHORE_RINGS_SNOOZE_1H_${chore_id}`, title: "Snooze 1h" },
    { action: `CHORE_RINGS_TOMORROW_${chore_id}`, title: "Tomorrow" },
    { action: `CHORE_RINGS_SKIP_${chore_id}`, title: "Skip" },
  ]);
});

test("a one-time chore gets no Skip button", async () => {
  const sent = await phoneMessageFor("Book the boiler service");
  expect(sent.data?.actions?.map((a) => a.title)).toEqual(["Done", "Snooze 1h", "Tomorrow"]);
});

test("Done completes the chore as the tapping user and clears the notification", async () => {
  await phoneMessageFor("Wipe the fridge");
  const { chore_id } = await chore("Wipe the fridge");
  await tap("DONE", "Wipe the fridge");
  await expect.poll(async () => (await chore("Wipe the fridge")).status).toBe("on_track");
  expect((await chore("Wipe the fridge")).last_completed_by).toBe("person.test_user");
  await expect
    .poll(async () => (await notifications(PHONE)).filter((m) => m.message === "clear_notification").map((m) => m.data?.tag))
    .toContain(chore_id);
});

test("Snooze 1h snoozes the chore for an hour", async () => {
  await phoneMessageFor("Defrost the freezer");
  const before = Date.now();
  await tap("SNOOZE_1H", "Defrost the freezer");
  await expect.poll(async () => (await chore("Defrost the freezer")).status).toBe("snoozed");
  const until = Date.parse(String((await chore("Defrost the freezer")).snoozed_until));
  expect(until - before).toBeGreaterThan(59 * 60_000);
  expect(until - before).toBeLessThan(61 * 60_000);
});

test("Tomorrow snoozes the chore until tomorrow at the household's due time", async () => {
  await phoneMessageFor("Clean the oven");
  await tap("TOMORROW", "Clean the oven");
  await expect.poll(async () => (await chore("Clean the oven")).status).toBe("snoozed");
  const until = new Date(String((await chore("Clean the oven")).snoozed_until));
  const local = (d: Date, opts: Intl.DateTimeFormatOptions) =>
    d.toLocaleString("en-GB", { timeZone: "Europe/Vilnius", ...opts });
  const tomorrow = new Date(Date.now() + 86_400_000);
  expect(local(until, { dateStyle: "short" })).toBe(local(tomorrow, { dateStyle: "short" }));
  expect(local(until, { timeStyle: "short" })).toBe("09:00");
});

test("Skip moves a repeating chore on without logging a completion", async () => {
  await phoneMessageFor("Dust the shelves");
  const before = await chore("Dust the shelves");
  await tap("SKIP", "Dust the shelves");
  await expect.poll(async () => (await chore("Dust the shelves")).next_due).not.toBe(before.next_due);
  const after = await chore("Dust the shelves");
  expect(Date.parse(String(after.next_due))).toBeGreaterThan(Date.now());
  expect(after.status).not.toBe("overdue");
  expect(after.last_completed).toBeNull();
});
