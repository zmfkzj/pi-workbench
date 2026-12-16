// Task list of the opt-in quality study. A-D are reused unchanged from ../policy-pilot-2/tasks; E-H are new.
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
export const REUSED = ["A-ledger-min-amount", "B-logger-migration", "C-msa-capability", "D-probe-retries"];
export const NEW = ["E-false-premise-ratelimit", "F-ambiguous-sort", "G-dst-scheduler", "H-vision-leakage"];
export const TASKS = [...REUSED, ...NEW];
export const taskDir = (task) => (REUSED.includes(task) ? join(here, "..", "..", "policy-pilot-2", "tasks", task) : join(here, "..", "tasks", task));
