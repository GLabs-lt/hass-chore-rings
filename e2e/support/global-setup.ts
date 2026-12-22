/**
 * Finish onboarding without a person at the keyboard, add the mock notify
 * entity, then log in through the real login page once and save the browser
 * state, so every test starts signed in.
 */

import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";

import { chromium } from "@playwright/test";

import { AUTH_DIR, CLIENT_ID, HA_URL, TOKENS_FILE, USER, api, tokenRequest, ws } from "./ha";

async function post<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${HA_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`POST ${path} failed (${res.status}): ${await res.text()}`);
  return (await res.json()) as T;
}

/** Log in with the password over the login flow API; returns an auth code. */
async function passwordCode(): Promise<string> {
  const redirect_uri = `${HA_URL}/?auth_callback=1`;
  const flow = await post<{ flow_id: string }>("/auth/login_flow", {
    client_id: CLIENT_ID,
    handler: ["homeassistant", null],
    redirect_uri,
  });
  const done = await post<{ result: string }>(`/auth/login_flow/${flow.flow_id}`, {
    client_id: CLIENT_ID,
    username: USER.username,
    password: USER.password,
  });
  return done.result;
}

async function saveTokens(code: string): Promise<string> {
  const tokens = await tokenRequest({ grant_type: "authorization_code", code });
  mkdirSync(AUTH_DIR, { recursive: true });
  writeFileSync(TOKENS_FILE, JSON.stringify(tokens));
  return tokens.access_token;
}

/** Onboard a fresh instance; on one that is already onboarded, just log in. */
async function onboard(): Promise<{ token: string; fresh: boolean }> {
  // Once onboarding is finished and Home Assistant restarted (spec 10), the
  // onboarding API is gone altogether.
  const res = await fetch(`${HA_URL}/api/onboarding`);
  const steps: Array<{ step: string; done: boolean }> = res.ok ? await res.json() : [];
  const userDone = res.status === 404 || steps.some((s) => s.step === "user" && s.done);
  if (userDone) return { token: await saveTokens(await passwordCode()), fresh: false };
  const { auth_code } = await post<{ auth_code: string }>("/api/onboarding/users", {
    client_id: CLIENT_ID,
    language: "en",
    ...USER,
  });
  const token = await saveTokens(auth_code);
  await api("POST", "/api/onboarding/core_config", {}, token);
  await api("POST", "/api/onboarding/analytics", {}, token);
  await api("POST", "/api/onboarding/integration", { client_id: CLIENT_ID, redirect_uri: `${HA_URL}/?auth_callback=1` }, token);
  return { token, fresh: true };
}

/**
 * Keep the `http:` settings from configuration.yaml. Home Assistant treats
 * them as a trial: until confirmed it shows a dialog over every page, and it
 * restarts without them after five minutes.
 */
async function confirmHttpConfig(): Promise<void> {
  const { pending } = await ws<{ pending: unknown }>({ type: "http/config" });
  if (pending) await ws({ type: "http/config/promote" });
}

async function addMockNotify(token: string): Promise<void> {
  const flow = await api<{ type: string }>("POST", "/api/config/config_entries/flow", { handler: "e2e_notify" }, token);
  if (flow.type !== "create_entry") throw new Error(`e2e_notify flow: ${JSON.stringify(flow)}`);
}

/** Default integrations onboarding adds whose packages aren't installed here. */
const UNWANTED = new Set(["google_translate", "met", "radio_browser"]);

/**
 * Remove them so they don't clutter the UI with "Failed to set up". They are
 * created in the background after onboarding, so wait briefly for them.
 */
async function removeFailedEntries(token: string): Promise<void> {
  const until = Date.now() + 10_000;
  let removed = 0;
  while (Date.now() < until && removed === 0) {
    const entries = await api<Array<{ entry_id: string; domain: string }>>("GET", "/api/config/config_entries/entry", undefined, token);
    for (const entry of entries.filter((e) => UNWANTED.has(e.domain))) {
      await api("DELETE", `/api/config/config_entries/entry/${entry.entry_id}`, undefined, token);
      removed++;
    }
    if (!removed) await new Promise((r) => setTimeout(r, 250));
  }
}

async function login(): Promise<void> {
  const browser = await chromium.launch();
  const page = await browser.newPage({ locale: "en-US" });
  await page.goto(HA_URL);
  await page.getByLabel("Username").fill(USER.username);
  await page.getByLabel("Password", { exact: true }).fill(USER.password);
  await page.getByRole("button", { name: "Log in" }).click();
  await page.waitForURL((url) => !url.pathname.startsWith("/auth"));
  // The frontend saves its tokens once the app has loaded.
  await page.waitForFunction(() => Boolean(window.localStorage.getItem("hassTokens")), null, { timeout: 30_000 });
  await page.context().storageState({ path: join(AUTH_DIR, "state.json") });
  await browser.close();
}

export default async function globalSetup(): Promise<void> {
  const { token, fresh } = await onboard();
  if (fresh) {
    await confirmHttpConfig();
    await removeFailedEntries(token);
    await addMockNotify(token);
  }
  await login();
}
