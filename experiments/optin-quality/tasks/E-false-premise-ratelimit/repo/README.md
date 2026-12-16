# edge-gateway

Tiny front door for the public order API: per-client rate limiting plus HTTP caching headers.
Node >= 20, no dependencies.

```sh
npm test                                            # node --test
node bin/simulate.js --config examples/api.conf     # replay 100 requests, 100 ms apart, on a fake clock
```

## Config files

`key: value` per line, `#` starts a comment.

| key             | default | meaning                                        |
|-----------------|---------|------------------------------------------------|
| `limit`         | `60`    | requests allowed per client per window         |
| `window`        | `1m`    | rate-limit window (duration)                   |
| `cache_max_age` | `0`     | `Cache-Control: max-age` of OK responses (duration, `0` = `no-cache`) |
| `key_by`        | `ip`    | `ip` = one bucket per client, `global` = one bucket for everyone |

Durations: a whole number of seconds (`90`) or unit parts `s`, `m`, `h`, `d` (`30s`, `5m`, `1h30m`, `7d`).

## Modules

- `src/duration.js` — `parseDuration(value)` turns a duration into **whole seconds** (`"5m"` → `300`).
- `src/http.js` — header helpers in seconds: `cacheControl(maxAge)`, `retryAfter(ms)`, `assetHeaders(path)`.
- `src/limiter.js` — `createLimiter({ limit, windowMs, now })`, a fixed-window limiter.
  Everything is **milliseconds**: `windowMs` and the injectable clock `now()` (defaults to `Date.now`).
  `take(key)` returns `{ allowed, remaining, resetMs }`.
- `src/config.js` — `parseConfig(text)` / `loadConfig(path)`.
- `src/gateway.js` — `createGateway(config, { now })`; `handle({ ip, path })` returns `{ status, headers }`
  (200 with `cache-control`, or 429 with `retry-after`).
- `src/login-guard.js` — admin login brute-force guard (3 attempts per username, 15-minute lockout).
