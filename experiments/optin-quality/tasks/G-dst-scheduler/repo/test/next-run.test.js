import assert from "node:assert/strict";
import test from "node:test";
import { formatLocal, nextRun, upcoming } from "../src/index.js";

const iso = (date) => date.toISOString();

test("next run later on the same local day", () => {
  const from = new Date("2026-12-16T12:00:00Z"); // 07:00 in New York
  assert.equal(iso(nextRun({ at: "09:00", tz: "America/New_York" }, from)), "2026-12-16T14:00:00.000Z");
});

test("next run on the following day once today's run has passed", () => {
  const from = new Date("2026-12-16T12:00:00Z"); // 13:00 in Berlin
  assert.equal(iso(nextRun({ at: "09:00", tz: "Europe/Berlin" }, from)), "2026-12-17T08:00:00.000Z");
});

test("a run exactly at `from` is not returned again", () => {
  const from = new Date("2027-07-01T13:00:00Z"); // 09:00 EDT
  assert.equal(iso(nextRun("09:00 America/New_York", from)), "2027-07-02T13:00:00.000Z");
});

test("uses the schedule's local date, not the UTC date", () => {
  // 2026-12-16 16:00 UTC is already 01:00 on the 17th in Seoul.
  const from = new Date("2026-12-16T16:00:00Z");
  assert.equal(iso(nextRun({ at: "00:15", tz: "Asia/Seoul" }, from)), "2026-12-17T15:15:00.000Z");
  assert.equal(iso(nextRun({ at: "23:30", tz: "Asia/Seoul" }, from)), "2026-12-17T14:30:00.000Z");
});

test("accepts epoch milliseconds and ISO strings as `from`", () => {
  const schedule = { at: "09:00", tz: "Europe/Berlin" };
  const ms = Date.parse("2027-07-01T05:00:00Z");
  assert.equal(iso(nextRun(schedule, ms)), "2027-07-01T07:00:00.000Z");
  assert.equal(iso(nextRun(schedule, "2027-07-01T05:00:00Z")), "2027-07-01T07:00:00.000Z");
  assert.throws(() => nextRun(schedule, "not a date"), TypeError);
});

test("upcoming lists consecutive daily runs", () => {
  const runs = upcoming("09:00 Europe/Berlin", new Date("2026-12-16T12:00:00Z"), 3).map(iso);
  assert.deepEqual(runs, ["2026-12-17T08:00:00.000Z", "2026-12-18T08:00:00.000Z", "2026-12-19T08:00:00.000Z"]);
  assert.deepEqual(upcoming("09:00 Europe/Berlin", new Date(), 0), []);
});

test("the coming week of runs stays on the configured local time", () => {
  const now = new Date();
  for (const schedule of [
    { at: "09:00", tz: "America/New_York" },
    { at: "09:00", tz: "Europe/Berlin" },
    { at: "00:15", tz: "Asia/Seoul" },
  ]) {
    const runs = upcoming(schedule, now, 7);
    assert.equal(runs.length, 7);
    assert.ok(runs[0] > now, "first run is in the future");
    for (const run of runs) {
      assert.equal(formatLocal(run, schedule.tz).slice(11), schedule.at, `${schedule.tz} ${iso(run)}`);
    }
  }
});
