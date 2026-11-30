/** Shared types for the Chore Rings cards. */

export type Status =
  | "scheduled"
  | "on_track"
  | "due_soon"
  | "due"
  | "overdue"
  | "snoozed"
  | "paused"
  | "out_of_season"
  | "done";

export type Unit = "hour" | "day" | "week" | "month" | "year";
export type Rotation = "none" | "round_robin" | "least_recent";

/** One chore as sent by `chore_rings/subscribe`. */
export interface Chore {
  chore_id: string;
  name: string;
  type: "interval" | "end_date";
  icon: string | null;
  emoji: string | null;
  area: string | null;
  labels: string[];
  assignees: string[];
  /** Who is responsible now; null means every assignee (or anyone). */
  assignee: string | null;
  rotation: Rotation;
  priority: "low" | "normal" | "high";
  effort: number | null;
  notes: string | null;
  status: Status;
  progress: number;
  /** Null for a usage-only chore below its usage limit. */
  next_due: string | null;
  days_until_due: number | null;
  cycle_start: string;
  last_completed: string | null;
  last_completed_by: string | null;
  snoozed_until: string | null;
  streak: number;
  grace_period: number;
  start: string;
  end: string | null;
  due_after: number | null;
  due_unit: Unit | null;
  repeats: boolean;
  repeat_from: "last_completion" | "fixed_interval";
  active: boolean;
  paused: boolean;
  due_soon_from: string | null;
  overdue_from: string | null;
  due_soon_at: number | null;
  due_soon_before: number | null;
  snooze_duration: number;
  season: [number, number] | null;
  undo_until: string | null;
  entity_id: string | null;
  /** Due by time alone (after any snooze); null for usage-only chores. */
  time_due: string | null;
  usage_entity: string | null;
  usage_limit: number | null;
  usage_mode: UsageMode | null;
  /** Use counted since the last completion, in the sensor's unit. */
  usage: number | null;
  usage_progress: number | null;
  usage_unit: string | null;
  usage_available: boolean | null;
  /** Made due ahead of time, by the usage limit or chore_rings.mark_due. */
  marked_due_at: string | null;
  marked_due_reason: "usage" | "action" | null;
}

export type UsageMode = "whichever_first" | "usage_only";

/** One assignee as sent by `chore_rings/subscribe`. */
export interface Person {
  person: string;
  name: string;
  picture: string | null;
  /** Chore ids the person is responsible for now, most urgent first. */
  assigned: string[];
  due: number;
  overdue: number;
  due_today: number;
  completed_this_week: number;
  streak: number;
}

export interface Snapshot {
  chores: Chore[];
  household_paused: boolean;
  people: Person[];
  summary: { score: number; overdue: number; due_today: number; due_soon: number };
}

export interface Completion {
  id: string;
  chore_id: string;
  completed_at: string;
  source: string;
  completed_by: string | null;
  note: string | null;
  was_overdue_by: number;
  /** Household-wide history only. */
  name?: string;
  emoji?: string | null;
}

export type AnimationMode = "full" | "reduced" | "off";
export type SortMode = "urgency" | "name" | "next_due";

/** Filter options shared by the grid and agenda cards. */
export interface FilterConfig {
  chores?: string[];
  area?: string[];
  label?: string[];
  status?: Status[];
  /** Only chores these people are responsible for now. */
  person?: string[];
  max_items?: number;
  hide_on_track?: boolean;
  show_scheduled?: boolean;
  sort?: SortMode;
}

export interface CardConfig extends FilterConfig {
  type: string;
  title?: string;
  chore_id?: string;
  /** Person card: the person entity. */
  person_entity?: string;
  /** History card: how many completions to show. */
  limit?: number;
  ring_size?: number;
  show_labels?: boolean;
  compact?: boolean;
  group_by_area?: boolean;
  animations?: AnimationMode;
  hold_time?: number;
  overdue_pulse?: boolean;
  show_add?: boolean;
  colors?: Partial<Record<"on_track" | "due_soon" | "due" | "overdue", string>>;
}

/** The parts of the frontend's `hass` object the cards use. */
export interface HomeAssistant {
  connection: {
    subscribeMessage<T>(
      callback: (message: T) => void,
      message: Record<string, unknown>,
    ): Promise<() => Promise<void>>;
  };
  callWS<T>(message: Record<string, unknown>): Promise<T>;
  callService(
    domain: string,
    service: string,
    data?: Record<string, unknown>,
  ): Promise<unknown>;
  states: Record<string, { state: string; attributes: Record<string, unknown> }>;
  areas?: Record<string, { area_id: string; name: string }>;
  labels?: Record<string, { label_id: string; name: string }>;
  locale?: { language: string };
  language?: string;
}
