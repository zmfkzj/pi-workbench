// Computing when a daily schedule fires next.
import { parseSchedule } from "./schedule.js";
import { localParts, offsetMinutes } from "./zone.js";

const MINUTE_MS = 60 * 1000;
const DAY_MS = 24 * 60 * MINUTE_MS;

function toMillis(from) {
  const ms = from instanceof Date ? from.getTime() : typeof from === "number" ? from : Date.parse(from);
  if (!Number.isFinite(ms)) throw new TypeError(`invalid instant: ${from}`);
  return ms;
}

/**
 * The first instant strictly after `from` at which `schedule` fires.
 * @param {object|string} schedule  { at: "HH:MM", tz } or "HH:MM Area/City"
 * @param {Date|number|string} [from]  defaults to now
 * @returns {Date}
 */
export function nextRun(schedule, from = new Date()) {
  const { hour, minute, tz } = parseSchedule(schedule);
  const start = toMillis(from);
  const offset = offsetMinutes(start, tz) * MINUTE_MS;
  const today = localParts(start, tz);
  let candidate = Date.UTC(today.year, today.month - 1, today.day, hour, minute) - offset;
  while (candidate <= start) candidate += DAY_MS;
  return new Date(candidate);
}

/**
 * The next `count` run instants after `from`, in order.
 * @returns {Date[]}
 */
export function upcoming(schedule, from = new Date(), count = 5) {
  if (!Number.isInteger(count) || count < 0) throw new RangeError(`count must be a non-negative integer, got ${count}`);
  if (count === 0) return [];
  const first = nextRun(schedule, from).getTime();
  return Array.from({ length: count }, (_, i) => new Date(first + i * DAY_MS));
}
