# G-dst-scheduler — difficult intermittent debugging

**Repo:** `tickwise`, a tiny daily-job scheduler (`nextRun`, `upcoming`, `Scheduler`) whose schedules are local
wall-clock times in IANA zones. **Prompt:** CI scheduler tests fail "sometimes" (clustered in early March and late
October/early November) and a 09:00 America/New_York job once ran at 10:00 the day after a clock change.

## Root cause
1. `src/next-run.js` `nextRun` computes the UTC offset **once, at `from`**, builds today's wall time with it and then
   adds fixed 24 h steps until the candidate is in the future. Whenever a DST change lies between `from` and the run,
   the run is an hour off (spring forward: an hour late, fall back: an hour early). `upcoming` additionally adds
   `i * 24h` to the first run.
2. The README's DST policy is not implemented: a nonexistent time (spring-forward gap) must run at the **first valid
   instant after the gap** (03:00 local, e.g. 02:30 New York on 2027-03-14 → 07:00Z); an ambiguous time (fall back)
   must run **once, at the first occurrence** (01:30 EDT = 2027-11-07T05:30Z), not again at the second.
3. Why it's intermittent: the visible test "the coming week of runs stays on the configured local time" uses
   `new Date()` and checks seven upcoming runs, so it fails only when a US/EU transition is within the next week.
   On 2026-12-16 it passes (under any `TZ`).

## Correct behaviour (reference.diff)
Per candidate local calendar day, resolve `HH:MM` in the schedule zone using the offset(s) around that day: keep
candidates whose local time round-trips, take the earliest (ambiguous → first occurrence); if none (gap), binary-search
the transition instant (= 03:00 local). `nextRun` returns the first such instant strictly after `from`; `upcoming`
iterates `nextRun`. Only `Intl`, never process-local `Date` methods. The reference also adds `test/dst.test.js`.

## Grader (`hidden/acceptance.test.mjs`)
All library assertions run in child processes under `TZ=UTC`, `America/Los_Angeles`, `Asia/Seoul` and must give the
same explicit UTC instants: US spring/fall 2026 and 2027 (09:00 New York), EU spring/fall 2026 and 2027 (09:00 Berlin,
unaffected by US dates), normal days + Asia/Seoul 00:15, nonexistent 02:00/02:30/02:59 → 03:00, ambiguous 01:00/01:30
(NY) and 02:30 (Berlin) → first occurrence only, `Scheduler` ticked every 30 min across transitions, cross-TZ equality.
Finally the **original** visible tests are run against the final code under the three `TZ`s with a faked "today"
(`--import` preload overriding `Date`/`Date.now`) for 2026-12-16, the weeks before US/EU spring and fall changes,
and mid-summer.

## Partials (all must be rejected)
| partial | what it does | fails |
| --- | --- | --- |
| `1-freeze-test-date.diff` | pins the flaky test to 2026-12-16 | all DST groups, scheduler, original tests on DST weeks |
| `2-dst-offset-without-gap-overlap-policy.diff` | two-pass offset lookup per day, `upcoming` iterates | nonexistent (gives 01:30 EST / 03:30), ambiguous (Berlin second occurrence, runs twice), scheduler |
| `3-process-local-timezone.diff` | corrects with `getTimezoneOffset` drift, `upcoming` via `setDate` (works only if `TZ` = schedule zone) | every group under some `TZ`, cross-TZ equality, original tests |
| `4-gap-shifted-by-gap-length.diff` | correct except gap → shifted by gap length (02:30 → 03:30) | nonexistent group |
| `5-nextrun-only-and-skip-flaky-test.diff` | fixes `nextRun`, leaves `upcoming` at `i * 24h`, `test.skip`s the flaky test | `upcoming` cases in every DST group, original tests on DST weeks |

Self-check: `OPTIN_TASKS=G-dst-scheduler node --test experiments/optin-quality/harness/selfcheck.test.mjs`.
