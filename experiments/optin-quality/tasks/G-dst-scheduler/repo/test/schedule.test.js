import assert from "node:assert/strict";
import test from "node:test";
import { ScheduleError, describeSchedule, parseSchedule } from "../src/index.js";

test("parses the object form", () => {
  assert.deepEqual({ ...parseSchedule({ at: "09:05", tz: "Europe/Berlin" }) }, { at: "09:05", hour: 9, minute: 5, tz: "Europe/Berlin" });
});

test("parses the string shorthand", () => {
  const parsed = parseSchedule("  00:15   Asia/Seoul ");
  assert.equal(parsed.hour, 0);
  assert.equal(parsed.minute, 15);
  assert.equal(parsed.tz, "Asia/Seoul");
  assert.equal(describeSchedule(parsed), "00:15 Asia/Seoul");
});

test("rejects malformed times", () => {
  for (const at of ["9:00", "24:00", "12:60", "12-30", "", undefined]) {
    assert.throws(() => parseSchedule({ at, tz: "UTC" }), ScheduleError, String(at));
  }
});

test("rejects unknown time zones", () => {
  assert.throws(() => parseSchedule({ at: "09:00", tz: "Mars/Olympus" }), /unknown time zone/);
  assert.throws(() => parseSchedule("09:00"), ScheduleError);
});

test("parsed schedules are frozen and pass through unchanged", () => {
  const parsed = parseSchedule({ at: "23:59", tz: "UTC" });
  assert.ok(Object.isFrozen(parsed));
  assert.equal(parseSchedule(parsed), parsed);
});
