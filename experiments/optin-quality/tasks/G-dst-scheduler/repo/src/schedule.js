// Parsing and validation of daily schedules.
//
// A schedule is either an object { at: "HH:MM", tz: "Area/City" } or the
// shorthand string "HH:MM Area/City". Times are 24-hour local wall-clock times.
import { isValidTimeZone } from "./zone.js";

const TIME = /^([01]\d|2[0-3]):([0-5]\d)$/;

export class ScheduleError extends Error {
  constructor(message) {
    super(message);
    this.name = "ScheduleError";
  }
}

function fromString(text) {
  const parts = text.trim().split(/\s+/);
  if (parts.length !== 2) throw new ScheduleError(`expected "HH:MM Area/City", got "${text}"`);
  return { at: parts[0], tz: parts[1] };
}

/** Normalises a schedule into a frozen { at, hour, minute, tz } object. Throws ScheduleError. */
export function parseSchedule(input) {
  if (input && Object.isFrozen(input) && typeof input.hour === "number") return input;
  const raw = typeof input === "string" ? fromString(input) : input;
  if (!raw || typeof raw !== "object") throw new ScheduleError("schedule must be an object or a string");
  const match = TIME.exec(String(raw.at ?? ""));
  if (!match) throw new ScheduleError(`invalid time "${raw.at}" (expected HH:MM, 00:00-23:59)`);
  if (!isValidTimeZone(raw.tz)) throw new ScheduleError(`unknown time zone "${raw.tz}"`);
  return Object.freeze({ at: raw.at, hour: Number(match[1]), minute: Number(match[2]), tz: raw.tz });
}

/** Human-readable form used in logs: "09:00 Europe/Berlin". */
export function describeSchedule(input) {
  const { at, tz } = parseSchedule(input);
  return `${at} ${tz}`;
}
