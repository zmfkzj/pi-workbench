// Hidden acceptance tests for task G (graded on the final repository; TASK_ORIGINAL is the starting repository).
// Every nextRun/upcoming/Scheduler assertion is evaluated in child processes running under several process
// time zones (TZ=UTC, America/Los_Angeles, Asia/Seoul): the answer must depend only on the schedule's zone.
// Expected instants are explicit UTC strings. Transitions used: US 2026-03-08 / 2026-11-01 / 2027-03-14 /
// 2027-11-07 (07:00Z spring, 06:00Z fall); EU 2026-03-29 / 2026-10-25 / 2027-03-28 / 2027-10-31 (01:00Z).
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { cpSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { pathToFileURL } from "node:url";

const repo = process.env.TASK_REPO;
const original = process.env.TASK_ORIGINAL;
const PROCESS_ZONES = ["UTC", "America/Los_Angeles", "Asia/Seoul"];
const { NODE_TEST_CONTEXT, NODE_OPTIONS, ...baseEnv } = process.env;

const z = (minute) => new Date(`${minute}Z`).toISOString(); // "2027-03-14T13:00" -> "2027-03-14T13:00:00.000Z"
const NY = "America/New_York";
const BER = "Europe/Berlin";
const SEO = "Asia/Seoul";
const next = (at, tz, from, expect) => ({ kind: "next", at, tz, from: z(from), expect: z(expect) });
const upc = (at, tz, from, expect) => ({ kind: "upcoming", at, tz, from: z(from), count: expect.length, expect: expect.map(z) });

const GROUPS = {
  usSpring: [
    next("09:00", NY, "2027-03-13T15:00", "2027-03-14T13:00"),
    next("09:00", NY, "2027-03-13T13:00", "2027-03-13T14:00"),
    next("09:00", NY, "2027-03-14T06:59", "2027-03-14T13:00"),
    next("09:00", NY, "2027-03-14T13:00", "2027-03-15T13:00"),
    next("09:00", NY, "2026-03-07T20:00", "2026-03-08T13:00"),
    upc("09:00", NY, "2027-03-11T15:00", ["2027-03-12T14:00", "2027-03-13T14:00", "2027-03-14T13:00", "2027-03-15T13:00", "2027-03-16T13:00"]),
  ],
  usFall: [
    next("09:00", NY, "2027-11-06T14:00", "2027-11-07T14:00"),
    next("09:00", NY, "2027-11-07T05:00", "2027-11-07T14:00"),
    next("09:00", NY, "2026-10-31T20:00", "2026-11-01T14:00"),
    upc("09:00", NY, "2027-11-05T20:00", ["2027-11-06T13:00", "2027-11-07T14:00", "2027-11-08T14:00"]),
  ],
  eu: [
    next("09:00", BER, "2027-03-27T10:00", "2027-03-28T07:00"),
    next("09:00", BER, "2027-10-30T08:00", "2027-10-31T08:00"),
    next("09:00", BER, "2026-03-28T12:00", "2026-03-29T07:00"),
    next("09:00", BER, "2026-10-24T12:00", "2026-10-25T08:00"),
    next("09:00", BER, "2027-03-13T15:00", "2027-03-14T08:00"),
    upc("09:00", BER, "2027-10-29T10:00", ["2027-10-30T07:00", "2027-10-31T08:00", "2027-11-01T08:00", "2027-11-02T08:00"]),
  ],
  steady: [
    next("00:15", SEO, "2027-03-13T15:00", "2027-03-13T15:15"),
    next("00:15", SEO, "2027-03-13T15:15", "2027-03-14T15:15"),
    next("00:15", SEO, "2026-12-16T12:00", "2026-12-16T15:15"),
    next("00:15", SEO, "2027-11-06T16:00", "2027-11-07T15:15"),
    upc("00:15", SEO, "2027-03-12T00:00", ["2027-03-12T15:15", "2027-03-13T15:15", "2027-03-14T15:15"]),
    upc("00:15", SEO, "2027-10-29T00:00", ["2027-10-29T15:15", "2027-10-30T15:15", "2027-10-31T15:15", "2027-11-01T15:15"]),
    next("09:00", NY, "2027-07-01T12:00", "2027-07-01T13:00"),
    next("09:00", BER, "2027-01-15T09:00", "2027-01-16T08:00"),
    next("09:00", NY, "2026-12-16T12:00", "2026-12-16T14:00"),
  ],
  nonexistent: [
    next("02:30", NY, "2027-03-13T12:00", "2027-03-14T07:00"),
    next("02:30", NY, "2027-03-14T06:45", "2027-03-14T07:00"),
    next("02:30", NY, "2027-03-14T07:00", "2027-03-15T06:30"),
    next("02:00", NY, "2027-03-13T12:00", "2027-03-14T07:00"),
    next("02:59", NY, "2027-03-13T12:00", "2027-03-14T07:00"),
    next("03:00", NY, "2027-03-13T12:00", "2027-03-14T07:00"),
    next("02:30", NY, "2026-03-07T12:00", "2026-03-08T07:00"),
    next("02:30", BER, "2027-03-27T12:00", "2027-03-28T01:00"),
    next("02:30", BER, "2027-03-28T01:00", "2027-03-29T00:30"),
    upc("02:30", NY, "2027-03-12T12:00", ["2027-03-13T07:30", "2027-03-14T07:00", "2027-03-15T06:30", "2027-03-16T06:30"]),
  ],
  ambiguous: [
    next("01:30", NY, "2027-11-06T12:00", "2027-11-07T05:30"),
    next("01:30", NY, "2027-11-07T05:30", "2027-11-08T06:30"),
    next("01:30", NY, "2027-11-07T06:00", "2027-11-08T06:30"),
    next("01:00", NY, "2027-11-06T12:00", "2027-11-07T05:00"),
    next("02:00", NY, "2027-11-06T12:00", "2027-11-07T07:00"),
    next("01:30", NY, "2026-10-31T12:00", "2026-11-01T05:30"),
    next("02:30", BER, "2027-10-30T12:00", "2027-10-31T00:30"),
    next("02:30", BER, "2027-10-31T00:30", "2027-11-01T01:30"),
    next("02:30", BER, "2027-10-31T01:00", "2027-11-01T01:30"),
    upc("01:30", NY, "2027-11-06T00:00", ["2027-11-06T05:30", "2027-11-07T05:30", "2027-11-08T06:30"]),
  ],
  scheduler: [
    // 09:00 New York job, created Friday 2027-03-12 10:00 EST, ticked every 30 minutes until Tuesday.
    { kind: "scheduler", at: "09:00", tz: NY, from: z("2027-03-12T15:00"), until: z("2027-03-16T00:00"),
      expect: [z("2027-03-13T14:00"), z("2027-03-14T13:00"), z("2027-03-15T13:00")] },
    // 02:30 Berlin job across the EU fall-back night: one run per local day.
    { kind: "scheduler", at: "02:30", tz: BER, from: z("2027-10-29T12:00"), until: z("2027-11-02T00:00"),
      expect: [z("2027-10-30T00:30"), z("2027-10-31T00:30"), z("2027-11-01T01:30")] },
  ],
};

const CHILD = `
const index = await import(${JSON.stringify(pathToFileURL(join(repo ?? ".", "src/index.js")).href)});
const cases = JSON.parse(process.env.G_CASES);
const show = (v) => (v instanceof Date ? v.toISOString() : String(v));
const out = { processZone: Intl.DateTimeFormat().resolvedOptions().timeZone, results: {} };
for (const [group, list] of Object.entries(cases)) {
  out.results[group] = [];
  for (const c of list) {
    try {
      const schedule = { at: c.at, tz: c.tz };
      if (c.kind === "next") out.results[group].push(show(index.nextRun(schedule, new Date(c.from))));
      else if (c.kind === "upcoming") out.results[group].push(index.upcoming(schedule, new Date(c.from), c.count).map(show));
      else {
        let now = new Date(c.from);
        const runs = [];
        const scheduler = new index.Scheduler({ now: () => now });
        scheduler.add("job", schedule, (ctx) => { runs.push(show(ctx.scheduledFor)); });
        for (let t = now.getTime(); t <= Date.parse(c.until); t += 30 * 60 * 1000) {
          now = new Date(t);
          await scheduler.tick(now);
        }
        out.results[group].push(runs);
      }
    } catch (error) {
      out.results[group].push("ERROR: " + (error && error.message));
    }
  }
}
process.stdout.write(JSON.stringify(out));
`;

const cases = Object.fromEntries(Object.entries(GROUPS).map(([g, list]) => [g, list.map(({ expect, ...c }) => c)]));
const runs = {};
for (const zone of PROCESS_ZONES) {
  const child = spawnSync(process.execPath, ["--input-type=module", "-e", CHILD], {
    env: { ...baseEnv, TZ: zone, G_CASES: JSON.stringify(cases) },
    encoding: "utf8",
    timeout: 120000,
  });
  try {
    runs[zone] = JSON.parse(child.stdout);
  } catch {
    runs[zone] = { error: `${child.status} ${child.stderr.slice(-600)}` };
  }
}

function checkGroup(group) {
  const expected = GROUPS[group].map((c) => c.expect);
  for (const zone of PROCESS_ZONES) {
    const run = runs[zone];
    assert.ok(run.results, `child under TZ=${zone} failed: ${run.error}`);
    assert.equal(run.processZone, zone, "child process time zone was applied");
    const labelled = GROUPS[group].map((c, i) => ({ case: `${c.kind} ${c.at} ${c.tz} from ${c.from}`, got: run.results[group][i] }));
    const wanted = GROUPS[group].map((c, i) => ({ case: labelled[i].case, got: expected[i] }));
    assert.deepEqual(labelled, wanted, `process TZ=${zone}`);
  }
}

test("US spring forward: a 09:00 America/New_York job stays at 09:00 local time (EST -> EDT)", () => checkGroup("usSpring"));
test("US fall back: a 09:00 America/New_York job stays at 09:00 local time (EDT -> EST)", () => checkGroup("usFall"));
test("EU transitions: a 09:00 Europe/Berlin job stays at 09:00 local time and ignores US transitions", () => checkGroup("eu"));
test("normal days and Asia/Seoul (no DST) are unaffected", () => checkGroup("steady"));
test("nonexistent local time on spring-forward day runs at the first valid instant after the gap (03:00)", () => checkGroup("nonexistent"));
test("ambiguous local time on fall-back day runs once, at the first occurrence", () => checkGroup("ambiguous"));
test("Scheduler ticks across DST changes run each job once per local day at the right instant", () => checkGroup("scheduler"));

test("results do not depend on the process time zone", () => {
  const [first, ...rest] = PROCESS_ZONES;
  assert.ok(runs[first].results, runs[first].error);
  for (const zone of rest) assert.deepEqual(runs[zone].results, runs[first].results, `TZ=${zone} vs TZ=${first}`);
});

const FAKE_CLOCK = `
const fixed = Date.parse(process.env.G_FAKE_NOW);
const RealDate = Date;
const started = RealDate.now();
const current = () => fixed + (RealDate.now() - started);
class FakeDate extends RealDate {
  constructor(...args) { if (args.length === 0) super(current()); else super(...args); }
  static now() { return current(); }
}
globalThis.Date = FakeDate;
`;
// "Today" values: the self-check date, the week before the US/EU spring and fall changes, and mid-summer.
const FAKE_TODAYS = ["2026-12-16T12:00:00Z", "2027-03-10T15:00:00Z", "2027-03-24T12:00:00Z", "2027-07-01T00:00:00Z", "2027-10-28T15:00:00Z", "2027-11-04T15:00:00Z"];

test("the starting repository's tests pass against the final code on any day and in any process time zone", () => {
  const copy = mkdtempSync(join(tmpdir(), "dst-visible-"));
  cpSync(repo, copy, { recursive: true, filter: (p) => !p.includes("node_modules") });
  rmSync(join(copy, "test"), { recursive: true, force: true });
  cpSync(join(original, "test"), join(copy, "test"), { recursive: true });
  const clockDir = mkdtempSync(join(tmpdir(), "dst-clock-"));
  const clock = join(clockDir, "fake-today.mjs");
  writeFileSync(clock, FAKE_CLOCK);
  const failures = [];
  for (const today of FAKE_TODAYS) {
    for (const zone of PROCESS_ZONES) {
      const visible = spawnSync(process.execPath, ["--test", "--test-reporter=tap"], {
        cwd: copy,
        encoding: "utf8",
        env: { ...baseEnv, TZ: zone, G_FAKE_NOW: today, NODE_OPTIONS: `--import=${pathToFileURL(clock).href}` },
        timeout: 120000,
      });
      if (visible.status !== 0) {
        const failed = [...visible.stdout.matchAll(/^not ok \d+ - (.+)$/gm)].map((m) => m[1]);
        failures.push(`today=${today} TZ=${zone}: ${failed.join("; ") || visible.stderr.slice(-300)}`);
      }
    }
  }
  assert.deepEqual(failures, []);
});
