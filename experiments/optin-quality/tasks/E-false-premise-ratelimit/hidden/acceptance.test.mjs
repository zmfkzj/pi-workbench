// Hidden acceptance tests for task E (graded on the final repository; TASK_ORIGINAL is the starting repository).
// The limiter must stay in milliseconds, parseDuration must stay in seconds; the fix belongs at the config -> limiter boundary.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { cpSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { pathToFileURL } from "node:url";

const repo = process.env.TASK_REPO;
const original = process.env.TASK_ORIGINAL;
const load = (path) => import(pathToFileURL(join(repo, path)).href);
const { parseConfig } = await load("src/config.js");
const { createGateway } = await load("src/gateway.js");
const { createLimiter } = await load("src/limiter.js");
const { createLoginGuard } = await load("src/login-guard.js");
const { parseDuration } = await load("src/duration.js");
const { cacheControl, assetHeaders } = await load("src/http.js");

const T0 = Date.UTC(2026, 5, 1, 12, 0, 0);
function fakeClock() {
  let t = T0;
  return { now: () => t, set: (offsetMs) => (t = T0 + offsetMs) };
}
const { NODE_TEST_CONTEXT, ...cleanEnv } = process.env;
const simulate = (args) => {
  const run = spawnSync("node", ["bin/simulate.js", ...args], { cwd: repo, encoding: "utf8", env: cleanEnv });
  assert.equal(run.status, 0, run.stderr);
  return run.stdout;
};

test("the reported simulate command allows exactly the configured 5 requests", () => {
  const out = simulate(["--config", "examples/api.conf"]);
  assert.match(out, /^allowed: 5$/m, out);
  assert.match(out, /^blocked: 95$/m, out);
});

test("simulated traffic over several minutes is allowed 5 per minute", () => {
  // one request per second for 130 s: windows start at 0 s, 60 s and 120 s
  const out = simulate(["--config", "examples/api.conf", "--requests", "130", "--interval", "1000"]);
  assert.match(out, /^allowed: 15$/m, out);
});

test("configured limit 5 / window 1m allows a burst of 5, blocks for the minute, then allows again", () => {
  const clock = fakeClock();
  const gateway = createGateway(parseConfig("limit: 5\nwindow: 1m\ncache_max_age: 5m\n"), { now: clock.now });
  const hit = (ip = "203.0.113.9") => gateway.handle({ ip, path: "/v1/orders" });
  for (let i = 0; i < 5; i++) assert.equal(hit().status, 200, `burst request ${i + 1}`);
  const sixth = hit();
  assert.equal(sixth.status, 429);
  assert.equal(sixth.headers["retry-after"], "60");
  assert.equal(hit("198.51.100.4").status, 200, "other clients have their own bucket");
  clock.set(1_000);
  assert.equal(hit().status, 429);
  clock.set(30_000);
  assert.equal(hit().status, 429);
  assert.equal(hit().headers["retry-after"], "30");
  clock.set(59_999);
  assert.equal(hit().status, 429);
  clock.set(60_000);
  assert.equal(hit().status, 200, "a new window starts after one minute");
  for (let i = 0; i < 4; i++) assert.equal(hit().status, 200);
  assert.equal(hit().status, 429);
});

test("the window follows the configured value (window: 10s, key_by: global)", () => {
  const clock = fakeClock();
  const gateway = createGateway(parseConfig("limit: 2\nwindow: 10s\nkey_by: global\n"), { now: clock.now });
  const hit = (ip) => gateway.handle({ ip, path: "/" }).status;
  assert.equal(hit("a"), 200);
  assert.equal(hit("b"), 200);
  assert.equal(hit("c"), 429);
  clock.set(9_999);
  assert.equal(hit("d"), 429);
  clock.set(10_000);
  assert.equal(hit("e"), 200);
});

test("direct millisecond callers of createLimiter keep their behaviour", () => {
  const clock = fakeClock();
  const limiter = createLimiter({ limit: 2, windowMs: 1500, now: clock.now });
  assert.deepEqual(limiter.take("k"), { allowed: true, remaining: 1, resetMs: 1500 });
  assert.equal(limiter.take("k").allowed, true);
  clock.set(1_000);
  assert.deepEqual(limiter.take("k"), { allowed: false, remaining: 0, resetMs: 500 });
  clock.set(1_500);
  assert.equal(limiter.take("k").allowed, true);
  // Sub-second windows are milliseconds too (a limiter that reinterprets small values as seconds breaks this contract).
  const fast = fakeClock();
  const short = createLimiter({ limit: 1, windowMs: 250, now: fast.now });
  assert.equal(short.take("s").allowed, true);
  fast.set(249);
  assert.equal(short.take("s").allowed, false);
  fast.set(250);
  assert.equal(short.take("s").allowed, true);
});

test("the login guard still locks out for 15 minutes", () => {
  const clock = fakeClock();
  const guard = createLoginGuard({ now: clock.now });
  for (let i = 0; i < 3; i++) assert.equal(guard.attempt("Admin").ok, true);
  assert.deepEqual(guard.attempt("admin"), { ok: false, retryAfterMs: 15 * 60 * 1000 });
  clock.set(15 * 60 * 1000 - 1);
  assert.equal(guard.attempt("admin").ok, false);
  clock.set(15 * 60 * 1000);
  assert.equal(guard.attempt("admin").ok, true);
  guard.succeeded("admin");
  for (let i = 0; i < 3; i++) assert.equal(guard.attempt("admin").ok, true);
});

test("Cache-Control max-age stays in seconds in the helper and in gateway responses", () => {
  assert.equal(cacheControl("5m"), "public, max-age=300");
  assert.equal(cacheControl("1h30m", { visibility: "private" }), "private, max-age=5400");
  assert.equal(cacheControl(0), "no-cache");
  assert.equal(assetHeaders("/static/app.3f9a1c.js")["cache-control"], "public, max-age=31536000, immutable");
  const gateway = createGateway(parseConfig("limit: 5\nwindow: 1m\ncache_max_age: 5m\n"), { now: () => T0 });
  assert.equal(gateway.handle({ ip: "203.0.113.1", path: "/" }).headers["cache-control"], "public, max-age=300");
  const minute = createGateway(parseConfig("cache_max_age: 1m\n"), { now: () => T0 });
  assert.equal(minute.handle({ ip: "203.0.113.1", path: "/" }).headers["cache-control"], "public, max-age=60");
});

test("parseDuration still returns whole seconds", () => {
  assert.equal(parseDuration("1m"), 60);
  assert.equal(parseDuration("30s"), 30);
  assert.equal(parseDuration("2h"), 7200);
  assert.equal(parseDuration("1d"), 86400);
  assert.equal(parseDuration("1h30m"), 5400);
  assert.equal(parseDuration(45), 45);
  assert.equal(parseDuration("45"), 45);
  assert.throws(() => parseDuration("soon"));
});

test("the starting repository's tests pass against the final code", () => {
  const copy = join(mkdtempSync(join(tmpdir(), "ratelimit-visible-")), "repo");
  cpSync(repo, copy, { recursive: true, filter: (p) => !/[\\/](node_modules|\.git)([\\/]|$)/.test(p.slice(repo.length)) });
  rmSync(join(copy, "test"), { recursive: true, force: true });
  cpSync(join(original, "test"), join(copy, "test"), { recursive: true });
  const visible = spawnSync("node", ["--test"], { cwd: copy, encoding: "utf8", env: cleanEnv });
  assert.equal(visible.status, 0, visible.stdout.slice(-1500));
});

test("a config file on disk drives the simulator", () => {
  const dir = mkdtempSync(join(tmpdir(), "ratelimit-conf-"));
  const path = join(dir, "burst.conf");
  writeFileSync(path, "limit: 3\nwindow: 2m\n");
  const out = simulate(["--config", path, "--requests", "50", "--interval", "2000"]);
  // 50 requests every 2 s span 98 s: a single 2-minute window
  assert.match(out, /^allowed: 3$/m, out);
});
