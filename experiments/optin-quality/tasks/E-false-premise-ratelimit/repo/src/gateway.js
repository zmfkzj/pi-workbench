// Request front door: rate limits each client (or everyone, key_by: global) and adds caching headers.
import { cacheControl, retryAfter } from "./http.js";
import { createLimiter } from "./limiter.js";

/**
 * @param {ReturnType<import("./config.js").parseConfig>} config
 * @param {{ now?: () => number }} [options] injectable clock (epoch ms)
 */
export function createGateway(config, { now = Date.now } = {}) {
  const { limit, window, keyBy } = config.rateLimit;
  const limiter = createLimiter({ limit, windowMs: window, now });

  return {
    /** @param {{ ip: string, path: string }} req */
    handle(req) {
      const key = keyBy === "global" ? "*" : req.ip;
      const result = limiter.take(key);
      const headers = { "x-ratelimit-limit": String(limit), "x-ratelimit-remaining": String(result.remaining) };
      if (!result.allowed) return { status: 429, headers: { ...headers, "retry-after": retryAfter(result.resetMs) } };
      return { status: 200, headers: { ...headers, "cache-control": cacheControl(config.cache.maxAge) } };
    },
  };
}
