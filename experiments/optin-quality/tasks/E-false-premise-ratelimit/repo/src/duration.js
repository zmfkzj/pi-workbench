// Human-friendly durations ("30s", "5m", "1h30m", "7d") as whole SECONDS.
// Seconds are what HTTP caching headers speak (Cache-Control max-age), which is where this helper started;
// config files use the same notation for every duration.

const UNIT_SECONDS = { s: 1, m: 60, h: 3600, d: 86400 };
const PART = /(\d+)\s*([smhd])/g;
const WHOLE = /^(\d+\s*[smhd]\s*)+$/;

/**
 * Parses a duration into whole seconds.
 * Accepts a non-negative integer (already seconds), a numeric string ("90") or unit parts ("1h30m", "2d").
 * @param {number|string} value
 * @returns {number} seconds
 */
export function parseDuration(value) {
  if (typeof value === "number") {
    if (!Number.isInteger(value) || value < 0) throw new RangeError(`invalid duration: ${value}`);
    return value;
  }
  if (typeof value !== "string") throw new TypeError(`invalid duration: ${String(value)}`);
  const text = value.trim().toLowerCase();
  if (/^\d+$/.test(text)) return Number(text);
  if (!WHOLE.test(text)) throw new SyntaxError(`invalid duration: "${value}"`);
  let total = 0;
  for (const [, amount, unit] of text.matchAll(PART)) total += Number(amount) * UNIT_SECONDS[unit];
  return total;
}
