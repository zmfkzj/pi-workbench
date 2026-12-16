// HTTP header helpers. Header values are in SECONDS (RFC 9111 max-age, RFC 9110 Retry-After).
import { parseDuration } from "./duration.js";

/**
 * Cache-Control value for a max age given in seconds or as a duration string ("5m").
 * A max age of 0 means "always revalidate".
 */
export function cacheControl(maxAge, { visibility = "public", immutable = false } = {}) {
  const seconds = parseDuration(maxAge);
  if (seconds === 0) return "no-cache";
  return [visibility, `max-age=${seconds}`, immutable && "immutable"].filter(Boolean).join(", ");
}

/** Retry-After value for a wait given in milliseconds: whole seconds, rounded up, at least 1. */
export function retryAfter(ms) {
  return String(Math.max(1, Math.ceil(ms / 1000)));
}

/** Headers for static assets: fingerprinted files (app.3f9a1c.js) never change, the rest revalidate hourly. */
export function assetHeaders(path) {
  const fingerprinted = /\.[0-9a-f]{6,}\.[a-z0-9]+$/i.test(path);
  return { "cache-control": fingerprinted ? cacheControl("365d", { immutable: true }) : cacheControl("1h") };
}
