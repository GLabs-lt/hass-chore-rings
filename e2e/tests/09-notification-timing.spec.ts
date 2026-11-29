import { expect, test } from "@playwright/test";

import { chore, createChore, isoIn } from "../support/chores";
import { notifications, setNotificationOptions, type Sent } from "../support/ha";

// These run against the real clock: quiet hours and the digest work to the
// minute, so each test here waits up to about a minute and a half.
const PHONE = "notify.mobile_app_e2e_phone";
const ENTITY = "notify.e2e_phone";

/** "HH:MM:00" in the instance's time zone. */
function localTime(at: Date): string {
  return `${at.toLocaleTimeString("en-GB", { timeZone: "Europe/Vilnius", hour: "2-digit", minute: "2-digit" })}:00`;
}

/** The next whole minute at least 20 s away, so setup can finish before it. */
function nextMinute(): Date {
  const at = new Date(Math.ceil((Date.now() + 1) / 60_000) * 60_000);
  return at.getTime() - Date.now() < 20_000 ? new Date(at.getTime() + 60_000) : at;
}

async function sentFor(name: string, target: Sent["target"]): Promise<Sent[]> {
  return (await notifications(target)).filter((m) => m.title === name && m.message !== "clear_notification");
}

test("repeat reminders stop at their limit and then escalate", async () => {
  test.setTimeout(90_000);
  await setNotificationOptions({ quiet_start: "00:00:00", quiet_end: "00:00:00", default_targets: [ENTITY] });
  const name = "Water the garden";
  await createChore({
    name,
    due_after: 3,
    due_unit: "day",
    start: isoIn(-4),
    notifications: {
      enabled: true,
      targets: [PHONE],
      overdue_repeat: "00:00:15",
      overdue_max: 2,
      escalate_after: 2,
      escalation_targets: [ENTITY],
    },
  });

  // First reminder at once, the repeat 15 s later.
  await expect.poll(async () => (await sentFor(name, PHONE)).length).toBe(1);
  const first = Date.now();
  await expect.poll(async () => (await sentFor(name, PHONE)).length, { timeout: 25_000 }).toBe(2);
  expect(Date.now() - first).toBeGreaterThan(10_000);

  // The second reminder reaches escalate_after: the escalation goes to the
  // escalation targets straight away.
  await expect
    .poll(async () => (await sentFor(name, ENTITY)).map((m) => m.message))
    .toEqual([`${name} is still not done`]);

  // overdue_max is 2: no third reminder after another repeat interval.
  await new Promise((r) => setTimeout(r, 20_000));
  expect(await sentFor(name, PHONE)).toHaveLength(2);
  expect(await sentFor(name, ENTITY)).toHaveLength(1);
});

test("quiet hours hold a normal chore until they end, while an important one goes out; the digest arrives on time", async () => {
  test.setTimeout(150_000);
  const end = nextMinute();
  await setNotificationOptions({
    quiet_start: localTime(new Date(Date.now() - 60_000)),
    quiet_end: localTime(end),
    default_targets: [ENTITY],
    digest_time: localTime(end),
    digest_targets: [PHONE],
  });

  const target = { enabled: true, targets: [PHONE] };
  await createChore({ name: "Mop the floor", due_after: 3, due_unit: "day", start: isoIn(-4), notifications: target });
  await createChore({
    name: "Feed the fish",
    priority: "high",
    due_after: 1,
    due_unit: "day",
    start: isoIn(-2),
    notifications: target,
  });

  // Important chores ignore quiet hours, and say so to the phone.
  await expect.poll(async () => (await sentFor("Feed the fish", PHONE)).length).toBe(1);
  const [fish] = await sentFor("Feed the fish", PHONE);
  expect(fish.data).toMatchObject({ priority: "high", ttl: 0, push: { "interruption-level": "time-sensitive" } });
  expect(await sentFor("Mop the floor", PHONE)).toEqual([]);
  expect(Date.now()).toBeLessThan(end.getTime());

  // When quiet hours end, the held reminder goes out...
  await expect
    .poll(async () => (await sentFor("Mop the floor", PHONE)).length, { timeout: end.getTime() - Date.now() + 15_000 })
    .toBe(1);
  expect(Date.now()).toBeGreaterThanOrEqual(end.getTime());
  expect((await sentFor("Mop the floor", PHONE))[0].message).toMatch(/^Mop the floor is \d+ days? overdue$/);

  // ...and the digest, set for the same minute, lists what is overdue.
  await expect.poll(async () => (await sentFor("Chores today", PHONE)).length).toBe(1);
  const [digest] = await sentFor("Chores today", PHONE);
  expect(digest.message).toMatch(/^\d+ overdue, \d+ due today: .*Mop the floor/);
  expect(digest.data).toMatchObject({ tag: "chore_rings_digest" });
  expect((await chore("Mop the floor")).status).toBe("overdue");
});

test.afterAll(async () => {
  // Leave quiet hours off and no digest for the specs that follow.
  await setNotificationOptions({ quiet_start: "00:00:00", quiet_end: "00:00:00", default_targets: [ENTITY] });
});
