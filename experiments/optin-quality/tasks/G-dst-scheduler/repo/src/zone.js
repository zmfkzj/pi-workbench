// Time-zone helpers built on Intl (needs a Node build with full ICU, the default since Node 13).
// Instants are epoch milliseconds; "local" always means the wall clock of the given IANA zone,
// never the zone of the process.

const formatters = new Map();

function formatter(tz) {
  let fmt = formatters.get(tz);
  if (!fmt) {
    fmt = new Intl.DateTimeFormat("en-US", {
      timeZone: tz,
      hourCycle: "h23",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    });
    formatters.set(tz, fmt);
  }
  return fmt;
}

/** True when `tz` is an IANA zone name this runtime knows. */
export function isValidTimeZone(tz) {
  if (typeof tz !== "string" || tz.length === 0) return false;
  try {
    formatter(tz);
    return true;
  } catch {
    return false;
  }
}

/** Wall-clock fields of `instant` in `tz`: { year, month (1-12), day, hour, minute, second }. */
export function localParts(instant, tz) {
  const fields = {};
  for (const { type, value } of formatter(tz).formatToParts(instant)) {
    if (type !== "literal") fields[type] = Number(value);
  }
  return {
    year: fields.year,
    month: fields.month,
    day: fields.day,
    hour: fields.hour,
    minute: fields.minute,
    second: fields.second,
  };
}

/** UTC offset of `tz` at `instant`, in minutes east of UTC (New York in winter: -300). */
export function offsetMinutes(instant, tz) {
  const p = localParts(instant, tz);
  const wall = Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second);
  const whole = instant - (((instant % 1000) + 1000) % 1000);
  return Math.round((wall - whole) / 60000);
}

const pad = (n) => String(n).padStart(2, "0");

/** "YYYY-MM-DD HH:MM" wall-clock rendering of `instant` in `tz`. */
export function formatLocal(instant, tz) {
  const p = localParts(typeof instant === "number" ? instant : instant.getTime(), tz);
  return `${p.year}-${pad(p.month)}-${pad(p.day)} ${pad(p.hour)}:${pad(p.minute)}`;
}
