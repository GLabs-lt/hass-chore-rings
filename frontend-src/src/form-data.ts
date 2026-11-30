/** The chore form's draft and its conversion to chore_rings action data. */

import { singleEmoji } from "./emoji";
import { fromLocalInput, toLocalInput } from "./logic";
import type { Chore, Rotation, Unit } from "./types";

export interface Draft {
  name: string;
  emoji: string;
  type: "interval" | "end_date";
  due_after: number;
  due_unit: Unit;
  repeats: boolean;
  repeat_from: "last_completion" | "fixed_interval";
  start: string;
  end: string;
  grace_hours: number;
  area_id: string;
  notes: string;
  priority: "low" | "normal" | "high";
  effort: string;
  assignees: string[];
  rotation: Rotation;
  /** Usage sensor; "" for none (time only). */
  usage_entity: string;
  usage_limit: string;
  usage_only: boolean;
}

export function draftFrom(chore?: Chore): Draft {
  return {
    name: chore?.name ?? "",
    emoji: chore?.emoji ?? "",
    type: chore?.type ?? "interval",
    due_after: chore?.due_after ?? 1,
    due_unit: chore?.due_unit ?? "week",
    repeats: chore ? chore.type === "interval" && chore.repeats : true,
    repeat_from: chore?.repeat_from ?? "last_completion",
    start: chore ? toLocalInput(chore.start) : "",
    end: chore ? toLocalInput(chore.end) : "",
    grace_hours: chore ? chore.grace_period / 3600 : 0,
    area_id: chore?.area ?? "",
    notes: chore?.notes ?? "",
    priority: chore?.priority ?? "normal",
    effort: chore?.effort ? String(chore.effort) : "",
    assignees: chore?.assignees ?? [],
    rotation: chore?.rotation ?? "none",
    usage_entity: chore?.usage_entity ?? "",
    usage_limit: chore?.usage_limit != null ? String(chore.usage_limit) : "",
    usage_only: chore?.usage_mode === "usage_only",
  };
}

function build(draft: Draft): Record<string, unknown> {
  const data: Record<string, unknown> = {
    name: draft.name.trim(),
    emoji: singleEmoji(draft.emoji) || null,
    type: draft.type,
    area_id: draft.area_id || null,
    notes: draft.notes.trim() || null,
    priority: draft.priority,
    effort: draft.effort ? Number(draft.effort) : null,
    grace_period: { hours: draft.grace_hours || 0 },
    assignees: draft.assignees,
    rotation: draft.assignees.length > 1 ? draft.rotation : "none",
  };
  // Only interval chores can be due by use; anything else clears it.
  const usage = draft.type === "interval" && draft.usage_entity !== "";
  data.usage_entity = usage ? draft.usage_entity : null;
  data.usage_limit = usage ? Number(draft.usage_limit) : null;
  if (usage) data.usage_mode = draft.usage_only ? "usage_only" : "whichever_first";
  if (draft.type === "interval") {
    data.due_after = draft.due_after;
    data.due_unit = draft.due_unit;
    data.repeats = draft.repeats;
    data.repeat_from = draft.repeat_from;
  } else {
    data.end = fromLocalInput(draft.end);
  }
  const start = fromLocalInput(draft.start);
  if (start) data.start = start;
  return data;
}

/** Turn a draft into action data; only changed fields when editing. */
export function draftToData(draft: Draft, original?: Chore): Record<string, unknown> {
  const data = build(draft);
  if (!original) {
    for (const key of Object.keys(data)) if (data[key] === null) delete data[key];
    // No grace period entered: let the household's default grace period apply.
    if (!draft.grace_hours) delete data.grace_period;
    if (!draft.assignees.length) {
      delete data.assignees;
      delete data.rotation;
    }
    if (data.usage_mode === "whichever_first") delete data.usage_mode;
    return data;
  }
  const before = build(draftFrom(original));
  for (const key of Object.keys(data)) {
    if (JSON.stringify(data[key]) === JSON.stringify(before[key])) delete data[key];
  }
  return data;
}

/**
 * Turn "Repeats" on or off. A repeating chore is an interval chore. A chore
 * that doesn't repeat becomes a one-time chore with a due date, except an
 * existing interval chore that already didn't repeat, which keeps its
 * "due after" so editing it changes nothing unexpected.
 */
export function setRepeats(draft: Draft, repeats: boolean, original?: Chore, now = Date.now()): Draft {
  if (repeats) return { ...draft, type: "interval", repeats: true };
  if (original?.type === "interval" && !original.repeats) return { ...draft, type: "interval", repeats: false };
  const end = draft.end || toLocalInput(new Date(now + 7 * 86400_000).toISOString()).replace(/T\d\d:\d\d$/, "T09:00");
  return { ...draft, type: "end_date", repeats: false, end };
}
