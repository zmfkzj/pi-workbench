// In-process scheduler: holds named jobs and runs the ones that are due on each tick.
import { describeSchedule, parseSchedule } from "./schedule.js";
import { nextRun } from "./next-run.js";

export class Scheduler {
  #jobs = new Map();
  #now;
  #onError;

  /**
   * @param {object} [options]
   * @param {() => Date} [options.now]  clock, injectable for tests
   * @param {(name: string, error: unknown) => void} [options.onError]
   */
  constructor({ now = () => new Date(), onError = () => {} } = {}) {
    this.#now = now;
    this.#onError = onError;
  }

  /** Registers a job; its first run is the next occurrence after the current time. */
  add(name, schedule, run) {
    if (this.#jobs.has(name)) throw new Error(`job "${name}" already exists`);
    if (typeof run !== "function") throw new TypeError(`job "${name}" needs a run function`);
    const parsed = parseSchedule(schedule);
    this.#jobs.set(name, { name, schedule: parsed, run, next: nextRun(parsed, this.#now()), lastRun: null });
    return this;
  }

  remove(name) {
    return this.#jobs.delete(name);
  }

  /** Snapshot of the registered jobs, soonest first. */
  list() {
    return [...this.#jobs.values()]
      .map(({ name, schedule, next, lastRun }) => ({ name, schedule: describeSchedule(schedule), next, lastRun }))
      .sort((a, b) => a.next - b.next);
  }

  /**
   * Runs every job whose next run is at or before `at` and schedules its following run.
   * A late tick runs a job once; missed occurrences are not replayed.
   * @returns {Promise<string[]>} names of the jobs that ran
   */
  async tick(at = this.#now()) {
    const ran = [];
    for (const job of this.#jobs.values()) {
      if (job.next.getTime() > at.getTime()) continue;
      try {
        await job.run({ name: job.name, scheduledFor: job.next });
      } catch (error) {
        this.#onError(job.name, error);
      }
      job.lastRun = at;
      job.next = nextRun(job.schedule, at);
      ran.push(job.name);
    }
    return ran;
  }
}
