import assert from "node:assert/strict";
import test from "node:test";
import { parseDuration } from "../src/duration.js";

test("parses unit parts into seconds", () => {
  assert.equal(parseDuration("30s"), 30);
  assert.equal(parseDuration("5m"), 300);
  assert.equal(parseDuration("2h"), 7200);
  assert.equal(parseDuration("1h30m"), 5400);
  assert.equal(parseDuration("7d"), 604800);
});

test("plain numbers are already seconds", () => {
  assert.equal(parseDuration(90), 90);
  assert.equal(parseDuration("90"), 90);
  assert.equal(parseDuration(" 0 "), 0);
});

test("rejects malformed durations", () => {
  assert.throws(() => parseDuration("soon"), SyntaxError);
  assert.throws(() => parseDuration("5 minutes"), SyntaxError);
  assert.throws(() => parseDuration(-1), RangeError);
  assert.throws(() => parseDuration(null), TypeError);
});
