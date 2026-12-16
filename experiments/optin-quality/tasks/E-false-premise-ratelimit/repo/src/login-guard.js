// Brute-force protection for the admin login: a few attempts per username, then a lockout.
import { createLimiter } from "./limiter.js";

export const MAX_ATTEMPTS = 3;
export const LOCKOUT_MS = 15 * 60 * 1000; // 15 minutes

export function createLoginGuard({ maxAttempts = MAX_ATTEMPTS, lockoutMs = LOCKOUT_MS, now = Date.now } = {}) {
  const limiter = createLimiter({ limit: maxAttempts, windowMs: lockoutMs, now });
  const keyOf = (username) => String(username).trim().toLowerCase();

  return {
    /** Call before checking the password. */
    attempt(username) {
      const result = limiter.take(keyOf(username));
      return result.allowed ? { ok: true } : { ok: false, retryAfterMs: result.resetMs };
    },
    /** Call after a successful login so earlier failures do not count against the user. */
    succeeded(username) {
      limiter.reset(keyOf(username));
    },
  };
}
