import { defineConfig, devices } from "@playwright/test";

import { HA_URL } from "./support/ha";

const CI = Boolean(process.env.CI);

/**
 * One fresh Home Assistant per run, shared by every test. The tests build on
 * each other (set up the integration, add chores, then act on them), so they
 * run in file order in a single worker and are never retried on their own.
 */
export default defineConfig({
  testDir: "./tests",
  fullyParallel: false,
  workers: 1,
  retries: 0,
  forbidOnly: CI,
  timeout: 60_000,
  expect: { timeout: 10_000 },
  reporter: CI ? [["list"], ["html", { open: "never" }], ["github"]] : [["list"], ["html", { open: "never" }]],
  globalSetup: "./support/global-setup.ts",
  use: {
    baseURL: HA_URL,
    storageState: "./.auth/state.json",
    locale: "en-US",
    timezoneId: "Europe/Vilnius",
    actionTimeout: 15_000,
    navigationTimeout: 30_000,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
    ...devices["Desktop Chrome"],
    viewport: { width: 1280, height: 900 },
  },
  webServer: {
    command: "./scripts/start-ha.sh",
    url: `${HA_URL}/manifest.json`,
    // E2E_REUSE=1 runs against an instance you started yourself (scripts/start-ha.sh).
    reuseExistingServer: Boolean(process.env.E2E_REUSE),
    timeout: 120_000,
    // Home Assistant writes its own log to .ha-config/home-assistant.log,
    // which CI uploads when a test fails.
    stdout: "ignore",
    stderr: "ignore",
    gracefulShutdown: { signal: "SIGTERM", timeout: 10_000 },
  },
});
