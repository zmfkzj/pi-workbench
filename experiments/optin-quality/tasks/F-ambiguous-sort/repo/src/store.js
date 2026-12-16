// Loads the directory snapshot. In production the snapshot is exported nightly from the HR system;
// here it is the JSON fixture in data/users.json.
import { readFileSync } from "node:fs";

const DEFAULT_PATH = new URL("../data/users.json", import.meta.url);
let cached = null;

/** Reads a directory snapshot from disk. Records are frozen: callers must copy before reordering. */
export function loadDirectory(path = DEFAULT_PATH) {
  const raw = JSON.parse(readFileSync(path, "utf8"));
  return Object.freeze({
    users: Object.freeze(raw.users.map((user) => Object.freeze({ ...user }))),
    teams: Object.freeze(raw.teams.map((team) => Object.freeze({ ...team }))),
  });
}

/** The default snapshot, loaded once per process. */
export function getDirectory() {
  cached ??= loadDirectory();
  return cached;
}
