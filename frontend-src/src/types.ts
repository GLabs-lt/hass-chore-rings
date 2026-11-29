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

/** One chore as sent by `chore_rings/subscribe`. */
export interface Chore {
  chore_id: string;
  name: string;
  type: "interval" | "end_date";
  icon: string | null;
  emoji: string | null;
  area: string | null;
  labels: string[];
  priority: "low" | "normal" | "high";
  effort: number | null;
  notes: string | null;
  status: Status;
  progress: number;
  next_due: string;
  days_until_due: number;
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
  overdue_from: string;
  due_soon_at: number | null;
  due_soon_before: number | null;
  snooze_duration: number;
  season: [number, number] | null;
  undo_until: string | null;
  entity_id: string | null;
}

export interface Snapshot {
  chores: Chore[];
  household_paused: boolean;
}

export interface Completion {
  id: string;
  chore_id: string;
  completed_at: string;
  source: string;
  completed_by: string | null;
  note: string | null;
  was_overdue_by: number;
}

export type AnimationMode = "full" | "reduced" | "off";
export type SortMode = "urgency" | "name" | "next_due";

/** Filter options shared by the grid and agenda cards. */
export interface FilterConfig {
  chores?: string[];
  area?: string[];
  label?: string[];
  status?: Status[];
  max_items?: number;
  hide_on_track?: boolean;
  show_scheduled?: boolean;
  sort?: SortMode;
}

export interface CardConfig extends FilterConfig {
  type: string;
  title?: string;
  chore_id?: string;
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
