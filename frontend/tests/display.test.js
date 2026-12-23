import test from "node:test";
import assert from "node:assert/strict";
import { serviceLevel } from "../src/time.js";
import { label, date } from "../src/api.js";
test("Active SLA", () =>
  assert.equal(serviceLevel({ breached: false }), "WITHIN_TARGET"));
test("Active breach", () =>
  assert.equal(serviceLevel({ breached: true }), "BREACHED"));
test("Late resolution", () =>
  assert.equal(
    serviceLevel({ breached: true, resolved_at: "2026-01-01" }),
    "BREACHED",
  ));
test("Resolution met", () =>
  assert.equal(
    serviceLevel({ breached: false, resolved_at: "2026-01-01" }),
    "MET",
  ));
test("Created time in IST", () =>
  assert.match(date("2026-12-21T08:30Z"), /14:00 IST/));
test("Status", () => assert.equal(label("IN_PROGRESS"), "In Progress"));
