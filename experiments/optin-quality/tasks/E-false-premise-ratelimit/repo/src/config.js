// Gateway config files: "key: value" lines, # comments, durations in the parseDuration notation (README).
import { readFileSync } from "node:fs";
import { parseDuration } from "./duration.js";

const DEFAULTS = { limit: "60", window: "1m", cache_max_age: "0", key_by: "ip" };
const KEY_BY = new Set(["ip", "global"]);

/** Raw "key: value" pairs. Unknown keys are an error so typos do not silently fall back to defaults. */
export function parseConfigText(text) {
  const raw = {};
  text.split(/\r?\n/).forEach((line, index) => {
    const trimmed = line.trim();
    if (trimmed === "" || trimmed.startsWith("#")) return;
    const colon = trimmed.indexOf(":");
    if (colon === -1) throw new SyntaxError(`line ${index + 1}: expected "key: value"`);
    const key = trimmed.slice(0, colon).trim();
    if (!(key in DEFAULTS)) throw new SyntaxError(`line ${index + 1}: unknown key "${key}"`);
    raw[key] = trimmed.slice(colon + 1).replace(/\s+#.*$/, "").trim();
  });
  return raw;
}

/** Typed gateway config. */
export function parseConfig(text) {
  const raw = { ...DEFAULTS, ...parseConfigText(text) };
  const limit = Number(raw.limit);
  if (!Number.isInteger(limit) || limit < 1) throw new RangeError(`limit must be a positive integer, got "${raw.limit}"`);
  if (!KEY_BY.has(raw.key_by)) throw new RangeError(`key_by must be "ip" or "global", got "${raw.key_by}"`);
  return {
    rateLimit: { limit, window: parseDuration(raw.window), keyBy: raw.key_by },
    cache: { maxAge: parseDuration(raw.cache_max_age) },
  };
}

export function loadConfig(path) {
  return parseConfig(readFileSync(path, "utf8"));
}
