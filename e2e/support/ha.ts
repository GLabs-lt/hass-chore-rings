/**
 * Talking to the test Home Assistant outside the browser: onboarding, tokens,
 * states and service calls. Tests use these to set up and to check what the
 * backend did; everything a user does goes through the UI.
 */

import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

export const HA_URL = process.env.E2E_HA_URL ?? "http://127.0.0.1:8123";
export const CLIENT_ID = `${HA_URL}/`;
export const USER = { name: "Test User", username: "tester", password: "e2e-password-123" };

const here = dirname(fileURLToPath(import.meta.url));
export const AUTH_DIR = join(here, "..", ".auth");
export const TOKENS_FILE = join(AUTH_DIR, "tokens.json");

interface Tokens {
  access_token: string;
  refresh_token: string;
  expires_in: number;
}

let cached: { token: string; until: number } | undefined;

/** Exchange an onboarding/login code or a refresh token for an access token. */
export async function tokenRequest(form: Record<string, string>): Promise<Tokens> {
  const res = await fetch(`${HA_URL}/auth/token`, {
    method: "POST",
    body: new URLSearchParams({ client_id: CLIENT_ID, ...form }),
  });
  if (!res.ok) throw new Error(`auth/token ${res.status}: ${await res.text()}`);
  return (await res.json()) as Tokens;
}

/** An access token for the test user, refreshed when it is about to expire. */
export async function accessToken(): Promise<string> {
  if (cached && cached.until > Date.now()) return cached.token;
  const { refresh_token } = JSON.parse(readFileSync(TOKENS_FILE, "utf8")) as Tokens;
  const tokens = await tokenRequest({ grant_type: "refresh_token", refresh_token });
  cached = { token: tokens.access_token, until: Date.now() + (tokens.expires_in - 60) * 1000 };
  return cached.token;
}

/** Call the REST API as the test user. */
export async function api<T = unknown>(method: string, path: string, body?: unknown, token?: string): Promise<T> {
  const res = await fetch(`${HA_URL}${path}`, {
    method,
    headers: {
      Authorization: `Bearer ${token ?? (await accessToken())}`,
      "Content-Type": "application/json",
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const text = await res.text();
  if (!res.ok) throw new Error(`${method} ${path} ${res.status}: ${text}`);
  return (text ? JSON.parse(text) : undefined) as T;
}

export interface State {
  entity_id: string;
  state: string;
  attributes: Record<string, unknown>;
}

/** Return an entity's state, or undefined if it doesn't exist. */
export async function getState(entityId: string): Promise<State | undefined> {
  try {
    return await api<State>("GET", `/api/states/${entityId}`);
  } catch (err) {
    if (String(err).includes(" 404:")) return undefined;
    throw err;
  }
}

/** Return every state whose entity id starts with a prefix. */
export async function statesWithPrefix(prefix: string): Promise<State[]> {
  const all = await api<State[]>("GET", "/api/states");
  return all.filter((s) => s.entity_id.startsWith(prefix));
}

/** Call an action and return its response, if it has one. */
export async function callService(domain: string, service: string, data: Record<string, unknown> = {}, returnResponse = false) {
  const query = returnResponse ? "?return_response" : "";
  return api<unknown>("POST", `/api/services/${domain}/${service}${query}`, data);
}

/** Chores as the integration reports them (`chore_rings.get_chores`). */
export async function getChores(): Promise<Array<Record<string, unknown>>> {
  const res = (await callService("chore_rings", "get_chores", {}, true)) as {
    service_response: { chores: Array<Record<string, unknown>> };
  };
  return res.service_response.chores;
}

export interface Sent {
  target: "notify.e2e_phone" | "notify.mobile_app_e2e_phone";
  title: string | null;
  message: string;
  /** Only the phone-like notify action gets data (buttons, tag). */
  data?: { tag?: string; group?: string; actions?: Array<{ action: string; title: string }>; [key: string]: unknown };
}

/** Messages the recording notify targets received, optionally for one target. */
export async function notifications(target?: Sent["target"]): Promise<Sent[]> {
  const state = await getState("notify.e2e_phone");
  const all = (state?.attributes.messages as Sent[] | undefined) ?? [];
  return target ? all.filter((m) => m.target === target) : all;
}

/** Poll until `fn` returns something truthy. */
export async function waitFor<T>(fn: () => Promise<T | undefined | false>, what: string, timeoutMs = 15_000): Promise<T> {
  const until = Date.now() + timeoutMs;
  let last: unknown;
  while (Date.now() < until) {
    try {
      const value = await fn();
      if (value) return value;
    } catch (err) {
      last = err;
    }
    await new Promise((r) => setTimeout(r, 250));
  }
  throw new Error(`Timed out waiting for ${what}${last ? `: ${String(last)}` : ""}`);
}

/** Send one command over the websocket API and return its result. */
export async function ws<T = unknown>(message: Record<string, unknown>): Promise<T> {
  const token = await accessToken();
  const socket = new WebSocket(`${HA_URL.replace(/^http/, "ws")}/api/websocket`);
  try {
    return await new Promise<T>((resolve, reject) => {
      socket.onerror = () => reject(new Error("websocket error"));
      socket.onmessage = (event) => {
        const msg = JSON.parse(String(event.data));
        if (msg.type === "auth_required") socket.send(JSON.stringify({ type: "auth", access_token: token }));
        else if (msg.type === "auth_ok") socket.send(JSON.stringify({ id: 1, ...message }));
        else if (msg.type === "auth_invalid") reject(new Error("websocket auth failed"));
        else if (msg.id === 1 && msg.type === "result") {
          if (msg.success) resolve(msg.result as T);
          else reject(new Error(`${String(message.type)}: ${JSON.stringify(msg.error)}`));
        }
      };
    });
  } finally {
    socket.close();
  }
}

/** Fire an event on the bus as the test user (`POST /api/events/<type>`). */
export async function fireEvent(type: string, data: Record<string, unknown> = {}): Promise<void> {
  await api("POST", `/api/events/${type}`, data);
}

/**
 * Save the integration's Notifications options over the options flow API,
 * as the Configure dialog would. Fields left out are cleared, like an empty
 * field in the form.
 */
export async function setNotificationOptions(values: Record<string, unknown>): Promise<void> {
  const [entry] = await api<Array<{ entry_id: string }>>("GET", "/api/config/config_entries/entry?domain=chore_rings");
  const flow = await api<{ flow_id: string }>("POST", "/api/config/config_entries/options/flow", {
    handler: entry.entry_id,
  });
  await api("POST", `/api/config/config_entries/options/flow/${flow.flow_id}`, { next_step_id: "notifications" });
  const done = await api<{ type: string }>("POST", `/api/config/config_entries/options/flow/${flow.flow_id}`, {
    home_only: false,
    weekly_summary: false,
    ...values,
  });
  if (done.type !== "create_entry") throw new Error(`Options not saved: ${JSON.stringify(done)}`);
  // Saving reloads the integration in the background: wait for it to unload
  // (if that wasn't already missed) and come back.
  const entryState = async () =>
    (await api<Array<{ state: string }>>("GET", "/api/config/config_entries/entry?domain=chore_rings"))[0].state;
  await waitFor(async () => (await entryState()) !== "loaded", "the reload to start", 2_000).catch(() => undefined);
  await waitFor(async () => (await entryState()) === "loaded", "Chore Rings to load again");
}
