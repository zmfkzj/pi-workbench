#!/usr/bin/env node
// Prints the next runs of a schedule in UTC and in the schedule's own zone.
//   node bin/next-runs.js 09:00 Europe/Berlin [count] [--from 2027-03-27T10:00:00Z]
import { formatLocal, parseSchedule, upcoming } from "../src/index.js";

const args = process.argv.slice(2);
const fromIndex = args.indexOf("--from");
let from = new Date();
if (fromIndex !== -1) {
  from = new Date(args[fromIndex + 1]);
  args.splice(fromIndex, 2);
}
const [at, tz, count = "5"] = args;

try {
  const schedule = parseSchedule({ at, tz });
  for (const run of upcoming(schedule, from, Number(count))) {
    console.log(`${run.toISOString()}  ${formatLocal(run, tz)} ${tz}`);
  }
} catch (error) {
  console.error(`next-runs: ${error.message}`);
  console.error("usage: next-runs HH:MM Area/City [count] [--from ISO-instant]");
  process.exit(2);
}
