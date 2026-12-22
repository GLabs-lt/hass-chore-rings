/** Unit tests for the shared chore subscription. */

import assert from "node:assert/strict";
import { test } from "node:test";

import { RETRY_MS, subscribeChores } from "../src/store";
import type { HomeAssistant, Snapshot } from "../src/types";

const SNAPSHOT = { chores: [] } as unknown as Snapshot;

/** A connection whose first `failures` subscriptions are refused. */
function fakeHass(failures: number) {
  const calls = { subscribed: 0, unsubscribed: 0 };
  const connection = {
    subscribeMessage: async (callback: (snapshot: Snapshot) => void) => {
      calls.subscribed += 1;
      if (calls.subscribed <= failures) throw { code: "not_loaded" };
      callback(SNAPSHOT);
      return async () => void (calls.unsubscribed += 1);
    },
  };
  return { hass: { connection } as unknown as HomeAssistant, calls };
}

const settle = () => new Promise((resolve) => setImmediate(resolve));

test("listeners share one subscription, ended by the last one", async () => {
  const { hass, calls } = fakeHass(0);
  const first = subscribeChores(hass, () => undefined);
  await settle();
  let got: Snapshot | undefined;
  const second = subscribeChores(hass, (snapshot) => (got = snapshot));
  assert.equal(got, SNAPSHOT);
  assert.equal(calls.subscribed, 1);
  first();
  first();
  await settle();
  assert.equal(calls.unsubscribed, 0);
  second();
  await settle();
  assert.equal(calls.unsubscribed, 1);
});

test("a refused subscription is tried again until it works", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const { hass, calls } = fakeHass(2);
  const seen: (string | undefined)[] = [];
  const stop = subscribeChores(hass, (snapshot, error) => seen.push(error ?? (snapshot && "chores")));
  await settle();
  t.mock.timers.tick(RETRY_MS);
  await settle();
  t.mock.timers.tick(RETRY_MS);
  await settle();
  assert.equal(calls.subscribed, 2, "the second wait is longer");
  t.mock.timers.tick(RETRY_MS);
  await settle();
  assert.deepEqual(seen, ["not_loaded", "not_loaded", "chores"]);
  stop();
});

test("no more tries once nobody listens", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const { hass, calls } = fakeHass(5);
  const stop = subscribeChores(hass, () => undefined);
  await settle();
  stop();
  t.mock.timers.tick(RETRY_MS * 10);
  await settle();
  assert.equal(calls.subscribed, 1);
});
