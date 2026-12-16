// Fixed-window rate limiter keyed by client.
// All times are MILLISECONDS: `windowMs` is the window length and `now()` returns epoch milliseconds
// (Date.now by default; tests and the simulator inject a fake clock).

/**
 * @param {{ limit: number, windowMs: number, now?: () => number, maxKeys?: number }} options
 */
export function createLimiter({ limit, windowMs, now = Date.now, maxKeys = 10_000 } = {}) {
  if (!Number.isInteger(limit) || limit < 1) throw new RangeError(`limit must be a positive integer, got ${limit}`);
  if (!Number.isFinite(windowMs) || windowMs <= 0) throw new RangeError(`windowMs must be a positive number, got ${windowMs}`);
  const windows = new Map(); // key -> { start, count }

  /** Drops windows that have already ended so the map does not grow without bound. */
  function sweep(t) {
    for (const [key, w] of windows) if (t - w.start >= windowMs) windows.delete(key);
  }

  return {
    limit,
    windowMs,
    /**
     * Counts one request for `key`.
     * @returns {{ allowed: boolean, remaining: number, resetMs: number }} resetMs = ms until the window ends
     */
    take(key = "*") {
      const t = now();
      let w = windows.get(key);
      if (!w || t - w.start >= windowMs) {
        if (!w && windows.size >= maxKeys) sweep(t);
        w = { start: t, count: 0 };
        windows.set(key, w);
      }
      const resetMs = w.start + windowMs - t;
      if (w.count >= limit) return { allowed: false, remaining: 0, resetMs };
      w.count += 1;
      return { allowed: true, remaining: limit - w.count, resetMs };
    },
    /** Forgets the window of `key` (e.g. after a successful login). */
    reset(key) {
      windows.delete(key);
    },
    size() {
      return windows.size;
    },
  };
}
