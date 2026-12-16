# tickwise

Tiny in-process scheduler for **daily** jobs. A job is defined by a local wall-clock time in an
IANA time zone, e.g. "every day at 09:00 in Europe/Berlin", and tickwise works out the matching
UTC instants. No dependencies; needs Node 20+ with full ICU (the default build).

```js
import { Scheduler, nextRun, upcoming } from "tickwise";

nextRun({ at: "09:00", tz: "Europe/Berlin" }, new Date("2026-12-16T12:00:00Z"));
// -> 2026-12-17T08:00:00.000Z  (09:00 CET)

upcoming("00:15 Asia/Seoul", new Date(), 3); // next three runs

const scheduler = new Scheduler();
scheduler.add("nightly-report", { at: "02:30", tz: "America/New_York" }, async () => { /* ... */ });
setInterval(() => scheduler.tick(), 30_000);
```

## Schedules

| form | example |
| --- | --- |
| object | `{ at: "09:00", tz: "Europe/Berlin" }` |
| string | `"09:00 Europe/Berlin"` |

`at` is a 24-hour `HH:MM` time (`00:00`–`23:59`); `tz` must be an IANA zone name
(`America/New_York`, `Europe/Berlin`, `Asia/Seoul`, `UTC`, ...). Invalid input throws `ScheduleError`.

## Semantics

- A job fires **once per local calendar day** at its wall-clock time in its own zone. The
  zone the process runs in (the `TZ` environment variable, the server's locale) never matters.
- `nextRun(schedule, from)` returns the first run strictly **after** `from`. Calling it again
  with the returned instant gives the following run.
- `upcoming(schedule, from, count)` returns the next `count` runs in order.
- Across daylight-saving changes the **local time stays fixed**, so the UTC instant moves:
  09:00 in New York is 14:00 UTC in winter and 13:00 UTC in summer. Two consecutive runs are
  therefore 23 or 25 hours apart around a clock change.

### Daylight-saving edge cases

On the days the clocks change, some local times do not exist and some occur twice. tickwise
handles them as follows; a job still runs exactly once on such a day.

- **Nonexistent time (spring forward).** If the scheduled time falls in the skipped hour, the job
  runs at the **first valid instant after the gap**, i.e. the moment the clocks jump. In
  America/New_York on 2027-03-14 the clocks go from 01:59:59 EST straight to 03:00 EDT, so both
  a `02:00` and a `02:30` job run at **03:00 EDT** (07:00 UTC). On the following day they are back
  at 02:00 / 02:30.
- **Ambiguous time (fall back).** If the scheduled time occurs twice, the job runs at the **first
  occurrence** (the earlier instant, still on daylight time) and is not repeated at the second.
  In America/New_York on 2027-11-07 a `01:30` job runs at 01:30 EDT (05:30 UTC) only.

## Scheduler

`new Scheduler({ now, onError })` keeps named jobs in memory. `tick(at)` runs every job whose next
run is due at `at` and computes its following run. A tick that comes late runs the job once;
missed occurrences are not replayed. `list()` returns the jobs ordered by next run.

## CLI

```
$ node bin/next-runs.js 09:00 Europe/Berlin 3 --from 2026-12-16T12:00:00Z
2026-12-17T08:00:00.000Z  2026-12-17 09:00 Europe/Berlin
2026-12-18T08:00:00.000Z  2026-12-18 09:00 Europe/Berlin
2026-12-19T08:00:00.000Z  2026-12-19 09:00 Europe/Berlin
```

## Development

```
npm test
```
