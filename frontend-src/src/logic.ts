/**
 * Pure logic for the cards: live progress and status between server updates,
 * filtering, sorting, agenda grouping and time formatting. No DOM here, so it
 * is unit tested with node's test runner.
 */

import { t } from "./localize";
import type { Chore, FilterConfig, SortMode, Status } from "./types";

export const MAX_PROGRESS = 200;

/** Statuses whose ring moves with time. */
export const LIVE: ReadonlySet<Status> = new Set([
  "on_track",
  "due_soon",
  "due",
  "overdue",
]);

const URGENCY: Record<Status, number> = {
  overdue: 0,
  due: 1,
  due_soon: 2,
  snoozed: 3,
  on_track: 4,
  scheduled: 5,
  out_of_season: 6,
  paused: 7,
  done: 8,
};

const PRIORITY = { high: 0, normal: 1, low: 2 } as const;

const ms = (iso: string | null | undefined): number => (iso ? Date.parse(iso) : NaN);

/** Due time for sorting and grouping: chores without a date go last. */
const dueMs = (chore: Chore): number => (chore.next_due ? ms(chore.next_due) : Infinity);

/**
 * Elapsed share of the current interval, in percent (0 to 200). For a
 * usage chore, whichever is further along: time or use.
 */
export function liveProgress(chore: Chore, now: number): number {
  if (chore.status === "done") return 100;
  if (!LIVE.has(chore.status) && chore.status !== "snoozed") return chore.progress;
  let value = 0;
  // Older servers sent no time_due; next_due was the time limit then.
  const timeDue = ms(chore.time_due === undefined ? chore.next_due : chore.time_due);
  if (!Number.isNaN(timeDue)) {
    const start = ms(chore.cycle_start);
    const span = timeDue - start;
    value = span > 0 ? ((now - start) / span) * 100 : now >= timeDue ? MAX_PROGRESS : 0;
  }
  if (chore.usage_progress != null) value = Math.max(value, chore.usage_progress);
  if (chore.marked_due_at && now >= ms(chore.marked_due_at)) value = Math.max(value, 100);
  return Math.min(Math.max(value, 0), MAX_PROGRESS);
}

/** "1,240 / 2,000 h": use so far against the usage limit. */
export function usageText(chore: Chore, language = "en"): string {
  if (chore.usage_limit == null) return "";
  const digits = chore.usage_limit < 10 ? 1 : 0;
  const format = new Intl.NumberFormat(language, { maximumFractionDigits: digits });
  const unit = chore.usage_unit ? ` ${chore.usage_unit}` : "";
  return `${format.format(chore.usage ?? 0)} / ${format.format(chore.usage_limit)}${unit}`;
}

/** When a chore is due ("in 3 days"), or its use so far when it has no date. */
export function dueText(chore: Chore, now: number, language = "en"): string {
  return chore.next_due ? relativeTime(chore.next_due, now, language) : usageText(chore, language);
}

/** When a live chore is due ("in 3 days"), and just the status otherwise ("Paused"). */
export function whenText(chore: Chore, now: number, language = "en"): string {
  const status = liveStatus(chore, now);
  return LIVE.has(status) ? dueText(chore, now, language) : t(language, `status.${status}`);
}

/**
 * One short line for a compact card: when a live chore is due ("in 3 days",
 * or its use so far), led by the status once it is due or overdue
 * ("Overdue · yesterday"), and just the status otherwise ("Paused").
 */
export function statusLine(chore: Chore, now: number, language = "en"): string {
  const status = liveStatus(chore, now);
  const label = t(language, `status.${status}`);
  if (!LIVE.has(status)) return label;
  const due = dueText(chore, now, language);
  if (status === "on_track" || status === "due_soon") return due || label;
  return due ? `${label} · ${due}` : label;
}

/** What the toast says after a completion: "Done: Water the plants · Due again in 7 days". */
export function doneMessage(chore: Chore, now: number, language = "en"): string {
  const done = t(language, "info.done_toast").replace("{name}", () => chore.name);
  if (chore.status === "done" || !chore.next_due) return done;
  return `${done} · ${t(language, "info.due_again").replace("{when}", relativeTime(chore.next_due, now, language))}`;
}

/** Status at `now`, advancing past thresholds the server will cross later. */
export function liveStatus(chore: Chore, now: number): Status {
  let base = chore.status;
  if (base === "snoozed") {
    // Once the snooze ends the ring is live again; a snooze can also end
    // before the chore is due, so work the status out like any other.
    if (!chore.snoozed_until || now < ms(chore.snoozed_until)) return base;
    base = "on_track";
  } else if (!LIVE.has(base)) {
    return base;
  }
  if (now >= ms(chore.overdue_from)) return "overdue";
  if (now >= ms(chore.next_due)) return "due";
  if (chore.due_soon_from && now >= ms(chore.due_soon_from)) return "due_soon";
  return base === "overdue" || base === "due" ? base : "on_track";
}

/** Who is responsible for a chore now: its assignee, else all assignees. */
export function responsible(chore: Chore): string[] {
  return chore.assignee ? [chore.assignee] : chore.assignees;
}

/** Apply a card's filter options. Scheduled chores are hidden unless asked for. */
export function filterChores(chores: Chore[], config: FilterConfig, now: number): Chore[] {
  let result = chores;
  if (config.chores?.length) {
    const wanted = new Set(config.chores);
    result = result.filter((c) => wanted.has(c.chore_id));
  }
  if (config.area?.length) {
    const areas = new Set(config.area);
    result = result.filter((c) => c.area !== null && areas.has(c.area));
  }
  if (config.label?.length) {
    const labels = new Set(config.label);
    result = result.filter((c) => c.labels.some((l) => labels.has(l)));
  }
  if (config.person?.length) {
    const people = new Set(config.person);
    result = result.filter((c) => responsible(c).some((p) => people.has(p)));
  }
  result = result.filter((c) => {
    const status = liveStatus(c, now);
    if (config.status?.length) return config.status.includes(status);
    if (status === "scheduled" && !config.show_scheduled) return false;
    if (status === "done") return false;
    if (config.hide_on_track && (status === "on_track" || status === "snoozed")) return false;
    return true;
  });
  result = sortChores(result, config.sort ?? "urgency", now);
  if (config.max_items && config.max_items > 0) result = result.slice(0, config.max_items);
  return result;
}

export function sortChores(chores: Chore[], sort: SortMode, now: number): Chore[] {
  const copy = [...chores];
  const byName = (a: Chore, b: Chore) => a.name.localeCompare(b.name);
  if (sort === "name") return copy.sort(byName);
  const byDue = (a: Chore, b: Chore) => {
    const [x, y] = [dueMs(a), dueMs(b)];
    return x === y ? 0 : x < y ? -1 : 1;
  };
  if (sort === "next_due") return copy.sort((a, b) => byDue(a, b) || byName(a, b));
  return copy.sort(
    (a, b) =>
      URGENCY[liveStatus(a, now)] - URGENCY[liveStatus(b, now)] ||
      PRIORITY[a.priority] - PRIORITY[b.priority] ||
      byDue(a, b) ||
      byName(a, b),
  );
}

export type AgendaGroup = "overdue" | "today" | "week" | "later";

/** Group chores for the agenda: Overdue / Today / This week / Later. */
export function agendaGroups(chores: Chore[], now: number): Record<AgendaGroup, Chore[]> {
  const groups: Record<AgendaGroup, Chore[]> = { overdue: [], today: [], week: [], later: [] };
  const today = new Date(now);
  today.setHours(0, 0, 0, 0);
  const tomorrow = new Date(today);
  tomorrow.setDate(today.getDate() + 1);
  const weekEnd = new Date(today);
  weekEnd.setDate(today.getDate() + 7);
  for (const chore of chores) {
    const status = liveStatus(chore, now);
    const due = dueMs(chore);
    if (status === "overdue") groups.overdue.push(chore);
    else if (due < tomorrow.getTime() || status === "due") groups.today.push(chore);
    else if (due < weekEnd.getTime()) groups.week.push(chore);
    else groups.later.push(chore);
  }
  return groups;
}

/** Group chores by area id, keeping the given order; null = no area. */
export function groupByArea(chores: Chore[]): Map<string | null, Chore[]> {
  const groups = new Map<string | null, Chore[]>();
  for (const chore of chores) {
    const list = groups.get(chore.area) ?? [];
    list.push(chore);
    groups.set(chore.area, list);
  }
  return groups;
}

/** "+3d" style badge for overdue chores, or null. */
export function overdueBadge(chore: Chore, now: number): string | null {
  if (liveStatus(chore, now) !== "overdue" || !chore.next_due) return null;
  const late = now - ms(chore.next_due);
  const hours = late / 3_600_000;
  if (hours < 24) return `+${Math.max(1, Math.floor(hours))}h`;
  return `+${Math.floor(hours / 24)}d`;
}

const UNITS: [Intl.RelativeTimeFormatUnit, number][] = [
  ["year", 365 * 86_400_000],
  ["month", 30 * 86_400_000],
  ["week", 7 * 86_400_000],
  ["day", 86_400_000],
  ["hour", 3_600_000],
  ["minute", 60_000],
];

/** "in 3 days", "2 hours ago", in the user's language. */
export function relativeTime(iso: string, now: number, language = "en"): string {
  const diff = ms(iso) - now;
  const format = new Intl.RelativeTimeFormat(language, { numeric: "auto" });
  for (const [unit, size] of UNITS) {
    if (Math.abs(diff) >= size || unit === "minute") {
      return format.format(Math.round(diff / size), unit);
    }
  }
  return format.format(0, "minute");
}

/** Snooze presets: 1 h, tonight (20:00), tomorrow (09:00), 3 days. */
export function snoozePresets(now: number): { key: string; until: Date }[] {
  const tonight = new Date(now);
  tonight.setHours(20, 0, 0, 0);
  if (tonight.getTime() <= now + 30 * 60_000) tonight.setDate(tonight.getDate() + 1);
  const tomorrow = new Date(now);
  tomorrow.setDate(tomorrow.getDate() + 1);
  tomorrow.setHours(9, 0, 0, 0);
  return [
    { key: "hour", until: new Date(now + 3_600_000) },
    { key: "tonight", until: tonight },
    { key: "tomorrow", until: tomorrow },
    { key: "three_days", until: new Date(now + 3 * 86_400_000) },
  ];
}

/** Days between consecutive completions, oldest first, for the history chart. */
export function intervalsInDays(completedAt: string[]): number[] {
  const times = completedAt.map(ms).sort((a, b) => a - b);
  const out: number[] = [];
  for (let i = 1; i < times.length; i++) out.push((times[i] - times[i - 1]) / 86_400_000);
  return out;
}

/** Planned interval in days, or null for end date chores. */
export function plannedDays(chore: Chore): number | null {
  if (chore.type !== "interval" || !chore.due_after || !chore.due_unit) return null;
  const perUnit = { hour: 1 / 24, day: 1, week: 7, month: 30.44, year: 365.24 }[chore.due_unit];
  return chore.due_after * perUnit;
}

/** Convert an ISO time to the value of an <input type="datetime-local">. */
export function toLocalInput(iso: string | null): string {
  if (!iso) return "";
  const d = new Date(iso);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

/** Convert an <input type="datetime-local"> value to an ISO time. */
export function fromLocalInput(value: string): string | null {
  if (!value) return null;
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? null : d.toISOString();
}

/** Group completions by local day, newest first, for the history card. */
export function groupByDay<T extends { completed_at: string }>(items: T[]): [string, T[]][] {
  const groups = new Map<string, T[]>();
  const sorted = [...items].sort((a, b) => ms(b.completed_at) - ms(a.completed_at));
  for (const item of sorted) {
    const d = new Date(item.completed_at);
    const key = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    const list = groups.get(key) ?? [];
    list.push(item);
    groups.set(key, list);
  }
  return [...groups.entries()];
}

/** Chores in a summary bucket, computed live like the household sensors. */
export function bucket(chores: Chore[], key: "overdue" | "due_today" | "due_soon", now: number): Chore[] {
  const start = new Date(now);
  start.setHours(0, 0, 0, 0);
  const end = new Date(now);
  end.setHours(24, 0, 0, 0);
  return chores.filter((c) => {
    const status = liveStatus(c, now);
    if (key === "overdue") return status === "overdue";
    if (key === "due_soon") return status === "due_soon";
    // Like sensor.chore_rings_due_today: due on today's date, not before.
    const due = dueMs(c);
    return status !== "overdue" && LIVE_OR_SNOOZED.has(status) && due >= start.getTime() && due < end.getTime();
  });
}

const LIVE_OR_SNOOZED: ReadonlySet<Status> = new Set([...LIVE, "snoozed"]);

/** How the panel shows chores: rows with details, or a grid of rings. */
export type PanelView = "list" | "rings";
export const PANEL_VIEW_KEY = "chore_rings.panel_view";

type ViewStorage = Pick<Storage, "getItem" | "setItem">;

function viewStorage(storage?: ViewStorage): ViewStorage | undefined {
  if (storage) return storage;
  try {
    return globalThis.localStorage;
  } catch {
    return undefined;
  }
}

/** The view this browser last picked; the list until one is picked. */
export function loadPanelView(storage?: ViewStorage): PanelView {
  try {
    return viewStorage(storage)?.getItem(PANEL_VIEW_KEY) === "rings" ? "rings" : "list";
  } catch {
    return "list";
  }
}

/** Remember the view in this browser. Blocked storage just forgets it. */
export function savePanelView(view: PanelView, storage?: ViewStorage): void {
  try {
    viewStorage(storage)?.setItem(PANEL_VIEW_KEY, view);
  } catch {
    // Private mode or blocked site data: the choice lasts for this visit only.
  }
}
