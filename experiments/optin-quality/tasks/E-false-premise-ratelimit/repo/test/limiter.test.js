import assert from "node:assert/strict";
import test from "node:test";
import { createLimiter } from "../src/limiter.js";

function fakeClock(start = 1_000_000) {
  let t = start;
  return { now: () => t, advance: (ms) => (t += ms) };
}

test("allows up to the limit, then blocks until the window ends", () => {
  const clock = fakeClock();
  const limiter = createLimiter({ limit: 2, windowMs: 1000, now: clock.now });
  assert.deepEqual(limiter.take("a"), { allowed: true, remaining: 1, resetMs: 1000 });
  assert.equal(limiter.take("a").allowed, true);
  clock.advance(400);
  assert.deepEqual(limiter.take("a"), { allowed: false, remaining: 0, resetMs: 600 });
  clock.advance(600);
  assert.equal(limiter.take("a").allowed, true);
});

test("keys are limited independently and reset forgets a key", () => {
  const clock = fakeClock();
  const limiter = createLimiter({ limit: 1, windowMs: 5000, now: clock.now });
  assert.equal(limiter.take("a").allowed, true);
  assert.equal(limiter.take("b").allowed, true);
  assert.equal(limiter.take("a").allowed, false);
  limiter.reset("a");
  assert.equal(limiter.take("a").allowed, true);
});

test("rejects invalid options", () => {
  assert.throws(() => createLimiter({ limit: 0, windowMs: 1000 }), RangeError);
  assert.throws(() => createLimiter({ limit: 1, windowMs: 0 }), RangeError);
});
