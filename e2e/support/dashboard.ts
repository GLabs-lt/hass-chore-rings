/** The test dashboard, built over the websocket API. */

import { ws } from "./ha";

export const DASHBOARD = "chores-e2e";

export interface View {
  title: string;
  path: string;
  type?: string;
  sections?: Array<{ type: string; cards: Array<Record<string, unknown>> }>;
  cards?: Array<Record<string, unknown>>;
}

/** Make sure the dashboard exists. */
export async function ensureDashboard(): Promise<void> {
  const dashboards = await ws<Array<{ url_path: string }>>({ type: "lovelace/dashboards/list" });
  if (!dashboards.some((d) => d.url_path === DASHBOARD))
    await ws({ type: "lovelace/dashboards/create", url_path: DASHBOARD, title: "Chores E2E", mode: "storage", show_in_sidebar: true, require_admin: false });
}

/** Add or replace one view, keeping the others. */
export async function putView(view: View): Promise<void> {
  await ensureDashboard();
  const config = await ws<{ views: View[] }>({ type: "lovelace/config", url_path: DASHBOARD }).catch(() => ({ views: [] as View[] }));
  const views = config.views.filter((v) => v.path !== view.path);
  views.push(view);
  await ws({ type: "lovelace/config/save", url_path: DASHBOARD, config: { ...config, views } });
}

/** A sections view with one grid section holding these cards. */
export function sectionsView(path: string, cards: Array<Record<string, unknown>>): View {
  return { title: path, path, type: "sections", sections: [{ type: "grid", cards }] };
}
