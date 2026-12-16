import assert from "node:assert/strict";
import test from "node:test";
import { parseConfig } from "../src/config.js";
import { createGateway } from "../src/gateway.js";
import { assetHeaders, cacheControl, retryAfter } from "../src/http.js";

test("cache-control max-age is in seconds", () => {
  assert.equal(cacheControl("5m"), "public, max-age=300");
  assert.equal(cacheControl(60, { visibility: "private" }), "private, max-age=60");
  assert.equal(cacheControl(0), "no-cache");
  assert.equal(assetHeaders("/static/app.3f9a1c.js")["cache-control"], "public, max-age=31536000, immutable");
  assert.equal(assetHeaders("/index.html")["cache-control"], "public, max-age=3600");
});

test("retry-after rounds milliseconds up to whole seconds", () => {
  assert.equal(retryAfter(1), "1");
  assert.equal(retryAfter(1500), "2");
  assert.equal(retryAfter(0), "1");
});

test("config parsing", () => {
  const config = parseConfig("# api\nlimit: 5   # per client\nwindow: 1m\ncache_max_age: 5m\nkey_by: global\n");
  assert.equal(config.rateLimit.limit, 5);
  assert.equal(config.rateLimit.keyBy, "global");
  assert.equal(config.cache.maxAge, 300);
  assert.equal(parseConfig("").rateLimit.limit, 60);
  assert.throws(() => parseConfig("limt: 5\n"), /unknown key "limt"/);
  assert.throws(() => parseConfig("limit: lots\n"), RangeError);
});

test("ok responses carry the configured cache headers", () => {
  const gateway = createGateway(parseConfig("limit: 5\ncache_max_age: 5m\n"), { now: () => 0 });
  const response = gateway.handle({ ip: "198.51.100.1", path: "/v1/orders" });
  assert.equal(response.status, 200);
  assert.equal(response.headers["cache-control"], "public, max-age=300");
  assert.equal(response.headers["x-ratelimit-remaining"], "4");
});
