import assert from "node:assert/strict";
import { test } from "node:test";

import { undoThen } from "../src/actions";
import { ALL_EMOJI, isSingleEmoji, singleEmoji, suggestEmoji } from "../src/emoji";
import { draftFrom as draftFromChore, draftToData, setRepeats } from "../src/form-data";
import {
  agendaGroups,
  bucket,
  filterChores,
  groupByDay,
  intervalsInDays,
  liveProgress,
  liveStatus,
  overdueBadge,
  plannedDays,
  responsible,
  snoozePresets,
  sortChores,
} from "../src/logic";
import { t } from "../src/localize";
import { choreForEntity } from "../src/tile-feature-logic";
import type { Chore } from "../src/types";

const DAY = 86_400_000;
const T0 = Date.parse("2026-12-01T07:00:00Z");
const iso = (ms: number) => new Date(ms).toISOString();

function chore(overrides: Partial<Chore> = {}): Chore {
  return {
    chore_id: "a",
    name: "Water plants",
    type: "interval",
    icon: null,
    emoji: "🪴",
    area: null,
    labels: [],
    assignees: [],
    assignee: null,
    rotation: "none",
    priority: "normal",
    effort: null,
    notes: null,
    status: "on_track",
    progress: 0,
    next_due: iso(T0 + 10 * DAY),
    days_until_due: 10,
    cycle_start: iso(T0),
    last_completed: null,
    last_completed_by: null,
    snoozed_until: null,
    streak: 0,
    grace_period: DAY / 1000,
    start: iso(T0),
    end: null,
    due_after: 10,
    due_unit: "day",
    repeats: true,
    repeat_from: "last_completion",
    active: true,
    paused: false,
    due_soon_from: iso(T0 + 8 * DAY),
    overdue_from: iso(T0 + 11 * DAY),
    due_soon_at: null,
    due_soon_before: null,
    snooze_duration: 86400,
    season: null,
    undo_until: null,
    entity_id: "sensor.water_plants_status",
    ...overrides,
  };
}

test("live progress follows the clock and caps at 200%", () => {
  const c = chore();
  assert.equal(liveProgress(c, T0 + 5 * DAY), 50);
  assert.equal(liveProgress(c, T0 + 15 * DAY), 150);
  assert.equal(liveProgress(c, T0 + 40 * DAY), 200);
  assert.equal(liveProgress(chore({ status: "paused", progress: 33 }), T0 + 9 * DAY), 33);
  assert.equal(liveProgress(chore({ status: "done" }), T0), 100);
});

test("live status crosses thresholds before the server says so", () => {
  const c = chore();
  assert.equal(liveStatus(c, T0 + DAY), "on_track");
  assert.equal(liveStatus(c, T0 + 8.5 * DAY), "due_soon");
  assert.equal(liveStatus(c, T0 + 10.5 * DAY), "due");
  assert.equal(liveStatus(c, T0 + 12 * DAY), "overdue");
  assert.equal(liveStatus(chore({ status: "paused" }), T0 + 12 * DAY), "paused");
  const snoozed = chore({ status: "snoozed", snoozed_until: iso(T0 + 10.2 * DAY) });
  assert.equal(liveStatus(snoozed, T0 + 10.1 * DAY), "snoozed");
  assert.equal(liveStatus(snoozed, T0 + 10.3 * DAY), "due");
});

test("a snooze that ends before the due date goes back to the live status", () => {
  const early = chore({ status: "snoozed", snoozed_until: iso(T0 + 2 * DAY) });
  assert.equal(liveStatus(early, T0 + DAY), "snoozed");
  assert.equal(liveStatus(early, T0 + 3 * DAY), "on_track");
  assert.equal(liveStatus(early, T0 + 8.5 * DAY), "due_soon");
  assert.equal(liveStatus(early, T0 + 12 * DAY), "overdue");
});

test("due today leaves out chores due on an earlier day", () => {
  // Due yesterday but still inside a three-day grace period: due, not today.
  const yesterday = chore({
    chore_id: "y",
    status: "due",
    next_due: iso(T0 - DAY),
    overdue_from: iso(T0 + 2 * DAY),
  });
  const today = chore({ chore_id: "t", next_due: iso(T0 + 3_600_000), due_soon_from: iso(T0 - DAY) });
  assert.deepEqual(bucket([yesterday, today], "due_today", T0).map((c) => c.chore_id), ["t"]);
});

test("a new chore without a grace period uses the household default", () => {
  const data = draftToData({ ...draftFromChore(), name: "Bins" });
  assert.equal("grace_period" in data, false);
  const withGrace = draftToData({ ...draftFromChore(), name: "Bins", grace_hours: 2 });
  assert.deepEqual(withGrace.grace_period, { hours: 2 });
});

test("filters hide scheduled and done chores, apply area, label and attention-only", () => {
  const list = [
    chore({ chore_id: "1", area: "kitchen" }),
    chore({ chore_id: "2", status: "scheduled" }),
    chore({ chore_id: "3", status: "done" }),
    chore({ chore_id: "4", labels: ["outdoor"], overdue_from: iso(T0), next_due: iso(T0) }),
  ];
  const ids = (cfg: object) => filterChores(list, cfg, T0 + DAY).map((c) => c.chore_id);
  assert.deepEqual(ids({}), ["4", "1"]);
  assert.deepEqual(ids({ show_scheduled: true }), ["4", "1", "2"]);
  assert.deepEqual(ids({ area: ["kitchen"] }), ["1"]);
  assert.deepEqual(ids({ label: ["outdoor"] }), ["4"]);
  assert.deepEqual(ids({ hide_on_track: true }), ["4"]);
  assert.deepEqual(ids({ chores: ["1", "2"] }), ["1"]);
  assert.deepEqual(ids({ max_items: 1 }), ["4"]);
  assert.deepEqual(ids({ status: ["scheduled"] }), ["2"]);
});

test("sorting by name and by next due", () => {
  const list = [
    chore({ chore_id: "b", name: "Bins", next_due: iso(T0 + 3 * DAY) }),
    chore({ chore_id: "a", name: "Airing", next_due: iso(T0 + 5 * DAY) }),
  ];
  assert.deepEqual(sortChores(list, "name", T0).map((c) => c.chore_id), ["a", "b"]);
  assert.deepEqual(sortChores(list, "next_due", T0).map((c) => c.chore_id), ["b", "a"]);
});

test("agenda groups", () => {
  const now = Date.parse("2026-12-01T10:00:00");
  const at = (days: number) => iso(now + days * DAY);
  const groups = agendaGroups(
    [
      chore({ chore_id: "late", next_due: at(-2), overdue_from: at(-2) }),
      chore({ chore_id: "today", next_due: at(0.2), overdue_from: at(1), due_soon_from: at(-1) }),
      chore({ chore_id: "week", next_due: at(3), overdue_from: at(4) }),
      chore({ chore_id: "later", next_due: at(20), overdue_from: at(21) }),
    ],
    now,
  );
  assert.deepEqual(
    Object.fromEntries(Object.entries(groups).map(([k, v]) => [k, v.map((c) => c.chore_id)])),
    { overdue: ["late"], today: ["today"], week: ["week"], later: ["later"] },
  );
});

test("overdue badge in hours then days", () => {
  const c = chore({ next_due: iso(T0), overdue_from: iso(T0) });
  assert.equal(overdueBadge(c, T0 + 3 * 3_600_000), "+3h");
  assert.equal(overdueBadge(c, T0 + 3 * DAY), "+3d");
  assert.equal(overdueBadge(chore(), T0), null);
});

test("snooze presets are in the future and ordered", () => {
  const now = Date.parse("2026-12-01T21:00:00");
  const presets = snoozePresets(now);
  assert.deepEqual(presets.map((p) => p.key), ["hour", "tonight", "tomorrow", "three_days"]);
  for (const p of presets) assert.ok(p.until.getTime() > now);
  assert.equal(presets[1].until.getHours(), 20);
});

test("history intervals and planned days", () => {
  assert.deepEqual(intervalsInDays([iso(T0 + 3 * DAY), iso(T0), iso(T0 + 10 * DAY)]), [3, 7]);
  assert.equal(plannedDays(chore()), 10);
  assert.equal(plannedDays(chore({ type: "end_date" })), null);
});

test("form data: only changed fields when editing", () => {
  const original = chore();
  const data = draftToData({ ...draftFromChore(original), name: "Water ferns" }, original);
  assert.deepEqual(data, { name: "Water ferns" });
});

test("localize falls back to English and to the key", () => {
  assert.equal(t("de", "status.overdue"), "Overdue");
  assert.equal(t("en", "nope.nothing"), "nope.nothing");
});


test("person filter follows the current assignee, else every assignee", () => {
  const shared = chore({ chore_id: "s", assignees: ["person.anna", "person.ben"] });
  const turn = chore({ chore_id: "t", assignees: ["person.anna", "person.ben"], assignee: "person.ben" });
  const anyone = chore({ chore_id: "x" });
  assert.deepEqual(responsible(turn), ["person.ben"]);
  assert.deepEqual(responsible(shared), ["person.anna", "person.ben"]);
  const ids = (person: string) =>
    filterChores([shared, turn, anyone], { person: [person] }, T0).map((c) => c.chore_id).sort();
  assert.deepEqual(ids("person.anna"), ["s"]);
  assert.deepEqual(ids("person.ben"), ["s", "t"]);
});

test("summary buckets are live", () => {
  const late = chore({ chore_id: "late", next_due: iso(T0 - 3 * DAY), overdue_from: iso(T0 - 2 * DAY), status: "overdue" });
  const today = chore({ chore_id: "today", next_due: iso(T0 + 3_600_000), due_soon_from: iso(T0 - DAY) });
  const later = chore({ chore_id: "later" });
  const all = [late, today, later];
  assert.deepEqual(bucket(all, "overdue", T0).map((c) => c.chore_id), ["late"]);
  assert.deepEqual(bucket(all, "due_today", T0).map((c) => c.chore_id), ["today"]);
  assert.deepEqual(bucket(all, "due_soon", T0).map((c) => c.chore_id), ["today"]);
});

test("completions group by local day, newest first", () => {
  const at = (ms: number) => ({ completed_at: iso(ms) });
  const groups = groupByDay([at(T0 - DAY), at(T0), at(T0 + 60_000)]);
  assert.equal(groups.length, 2);
  assert.equal(groups[0][1][0].completed_at, iso(T0 + 60_000));
});

test("new assignee fields round-trip through the form", () => {
  const original = chore({ assignees: ["person.anna"], rotation: "none" });
  const draft = { ...draftFromChore(original), assignees: ["person.anna", "person.ben"], rotation: "round_robin" as const };
  assert.deepEqual(draftToData(draft, original), {
    assignees: ["person.anna", "person.ben"],
    rotation: "round_robin",
  });
  const fresh = draftToData({ ...draftFromChore(), name: "Dust" });
  assert.equal("assignees" in fresh, false);
});

test("tile feature finds the chore by status sensor or chore_id attribute", () => {
  const c = chore();
  assert.equal(choreForEntity([c], "sensor.water_plants_status")?.chore_id, "a");
  assert.equal(choreForEntity([c], "sensor.other", { chore_id: "a" })?.chore_id, "a");
  assert.equal(choreForEntity([c], "sensor.other", {}), undefined);
  assert.equal(choreForEntity([c], undefined), undefined);
});

test("skip or snooze from the mini menu stops when the undo fails", async () => {
  const calls: string[] = [];
  const step = (name: string, ok: boolean) => async () => {
    calls.push(name);
    return ok;
  };
  assert.equal(await undoThen(step("undo", false), step("skip", true)), false);
  assert.deepEqual(calls, ["undo"]);
  assert.equal(await undoThen(step("undo", true), step("skip", true)), true);
  assert.deepEqual(calls, ["undo", "undo", "skip"]);
});

test("emoji guess matches whole words and prefers the longest", () => {
  assert.equal(suggestEmoji("Vacuum the hallway"), "🧹");
  assert.equal(suggestEmoji("Water the plants"), "🌱");
  assert.equal(suggestEmoji("Drink water"), "💧");
  assert.equal(suggestEmoji("Buy toilet paper"), "🧻");
  assert.equal(suggestEmoji("Clean toilet"), "🚽");
  assert.equal(suggestEmoji("Take out the bins"), "🗑️");
  // "carpet" is neither a car nor a pet, and "toilet" holds no oil.
  assert.equal(suggestEmoji("Carpet"), null);
  assert.equal(suggestEmoji(""), null);
  assert.equal(new Set(ALL_EMOJI).size, ALL_EMOJI.length);
});

test("the custom emoji box keeps a single emoji and drops other text", () => {
  assert.equal(singleEmoji("hello world"), "");
  assert.equal(singleEmoji("abc🧹def"), "🧹");
  // A newly typed emoji replaces the one already there.
  assert.equal(singleEmoji("🧹🪴"), "🪴");
  // Sequences stay whole: ZWJ, skin tones, flags, tag flags, keycaps.
  for (const e of ["👨‍👩‍👧‍👦", "👩🏽‍🍳", "🏳️‍🌈", "🇱🇹", "🏴󠁧󠁢󠁳󠁣󠁴󠁿", "1️⃣", "🗑️", "❤️"]) {
    assert.equal(singleEmoji(`x${e}y`), e, e);
    assert.ok(isSingleEmoji(e), e);
  }
  assert.equal(singleEmoji("123 #"), "");
  assert.ok(!isSingleEmoji("🧹🧹"));
  assert.ok(!isSingleEmoji("a"));
  assert.ok(!isSingleEmoji(""));
  assert.ok(ALL_EMOJI.every(isSingleEmoji));
  assert.equal(draftToData({ ...draftFromChore(), name: "Bins", emoji: "bins🗑️!" }).emoji, "🗑️");
  assert.equal(draftToData({ ...draftFromChore(), name: "Bins", emoji: "bins" }).emoji ?? null, null);
});

test("a new chore repeats weekly by default", () => {
  const data = draftToData({ ...draftFromChore(), name: "Bins" });
  assert.equal(data.type, "interval");
  assert.equal(data.repeats, true);
  assert.equal(data.due_after, 1);
  assert.equal(data.due_unit, "week");
});

test("turning Repeats off makes a one-time chore due in a week", () => {
  const now = new Date(2026, 10, 29, 15, 30).getTime();
  const draft = setRepeats({ ...draftFromChore(), name: "Renew passport" }, false, undefined, now);
  assert.equal(draft.type, "end_date");
  assert.equal(draft.end, "2026-12-06T09:00");
  const data = draftToData(draft);
  assert.equal(data.type, "end_date");
  assert.equal("repeats" in data, false);
  // Back on: an interval chore again, keeping the date in case it's toggled back.
  const back = setRepeats(draft, true);
  assert.equal(back.type, "interval");
  assert.equal(back.repeats, true);
  assert.equal(setRepeats(back, false, undefined, now).end, "2026-12-06T09:00");
});

test("an interval chore that didn't repeat keeps its due-after when edited", () => {
  const original = chore({ repeats: false });
  const draft = draftFromChore(original);
  assert.equal(draft.repeats, false);
  const toggled = setRepeats(setRepeats(draft, true, original), false, original);
  assert.equal(toggled.type, "interval");
  assert.deepEqual(draftToData(toggled, original), {});
});

test("an end-date chore shows Repeats off", () => {
  assert.equal(draftFromChore(chore({ type: "end_date", repeats: true, end: iso(T0 + DAY) })).repeats, false);
});
