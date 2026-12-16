import assert from "node:assert/strict";
import test from "node:test";
import { Scheduler } from "../src/index.js";

function clock(start) {
  let current = new Date(start);
  return {
    now: () => current,
    set: (value) => {
      current = new Date(value);
    },
  };
}

test("runs a job when it becomes due and schedules the next day", async () => {
  const time = clock("2026-12-16T12:00:00Z");
  const scheduler = new Scheduler({ now: time.now });
  const calls = [];
  scheduler.add("report", { at: "09:00", tz: "America/New_York" }, (ctx) => calls.push(ctx.scheduledFor.toISOString()));

  assert.deepEqual(await scheduler.tick(new Date("2026-12-16T13:59:00Z")), []);
  assert.deepEqual(await scheduler.tick(new Date("2026-12-16T14:00:30Z")), ["report"]);
  assert.deepEqual(calls, ["2026-12-16T14:00:00.000Z"]);
  assert.equal(scheduler.list()[0].next.toISOString(), "2026-12-17T14:00:00.000Z");
});

test("a late tick runs the job once and skips missed occurrences", async () => {
  const time = clock("2026-12-16T12:00:00Z");
  const scheduler = new Scheduler({ now: time.now });
  let count = 0;
  scheduler.add("cleanup", "00:15 Asia/Seoul", () => count++);
  assert.deepEqual(await scheduler.tick(new Date("2026-12-19T00:00:00Z")), ["cleanup"]);
  assert.equal(count, 1);
  assert.equal(scheduler.list()[0].next.toISOString(), "2026-12-19T15:15:00.000Z");
});

test("errors are reported and do not stop rescheduling", async () => {
  const errors = [];
  const scheduler = new Scheduler({ now: () => new Date("2026-12-16T12:00:00Z"), onError: (name, e) => errors.push([name, e.message]) });
  scheduler.add("flaky", "13:00 UTC", () => {
    throw new Error("boom");
  });
  assert.deepEqual(await scheduler.tick(new Date("2026-12-16T13:00:00Z")), ["flaky"]);
  assert.deepEqual(errors, [["flaky", "boom"]]);
  assert.equal(scheduler.list()[0].next.toISOString(), "2026-12-17T13:00:00.000Z");
});

test("list orders jobs by next run and rejects duplicates", () => {
  const scheduler = new Scheduler({ now: () => new Date("2026-12-16T12:00:00Z") });
  scheduler.add("berlin", "09:00 Europe/Berlin", () => {});
  scheduler.add("new-york", "09:00 America/New_York", () => {});
  assert.deepEqual(scheduler.list().map((job) => [job.name, job.schedule]), [
    ["new-york", "09:00 America/New_York"],
    ["berlin", "09:00 Europe/Berlin"],
  ]);
  assert.throws(() => scheduler.add("berlin", "10:00 Europe/Berlin", () => {}), /already exists/);
  assert.equal(scheduler.remove("berlin"), true);
  assert.equal(scheduler.list().length, 1);
});
