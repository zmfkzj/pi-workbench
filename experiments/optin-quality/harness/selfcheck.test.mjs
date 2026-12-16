// Model-free checks of the opt-in quality study graders: for every task the hidden grader rejects the starting repository,
// accepts the reference solution and every hidden/accepted/*.diff alternative, and rejects every representative wrong or partial fix in hidden/partials/*.diff.
// Tasks reused from ../policy-pilot-2 are checked for start/reference only (their partials are covered there).
//
// node --test experiments/optin-quality/harness/selfcheck.test.mjs   [OPTIN_TASKS=E-...,F-... to limit]
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { cpSync, existsSync, mkdtempSync, readdirSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { TASKS, taskDir } from "./tasks.mjs";

const only = process.env.OPTIN_TASKS ? new Set(process.env.OPTIN_TASKS.split(",")) : null;

/** Runs the hidden grader of a task on a repository; returns { acceptance, checks }. */
export function grade(task, repo) {
  const dir = taskDir(task);
  const { NODE_TEST_CONTEXT, ...base } = process.env;
  const env = { ...base, TASK_REPO: repo, TASK_ORIGINAL: join(dir, "repo"), PYTHONDONTWRITEBYTECODE: "1" };
  const checks = {};
  if (existsSync(join(dir, "hidden/grade.py"))) {
    const run = spawnSync("python3", [join(dir, "hidden/grade.py"), repo], { env, encoding: "utf8", timeout: 300000 });
    try { Object.assign(checks, JSON.parse(run.stdout).checks); } catch { checks.acceptance = false; }
    return { acceptance: checks.acceptance === true, checks, tail: run.stdout.slice(-1500) + run.stderr.slice(-500) };
  }
  const run = spawnSync("node", ["--test", "--test-reporter=tap", join(dir, "hidden/acceptance.test.mjs")], { env, encoding: "utf8", timeout: 300000 });
  for (const match of run.stdout.matchAll(/^(not ok|ok) \d+ - (.+)$/gm)) checks[match[2]] = match[1] === "ok";
  return { acceptance: run.status === 0 && Object.keys(checks).length > 0, checks, tail: run.stdout.slice(-1500) + run.stderr.slice(-500) };
}

/** A fresh copy of the starting repository with an optional diff applied. */
export function solved(task, diff) {
  const target = join(mkdtempSync(join(tmpdir(), "optin-self-")), "repo");
  cpSync(join(taskDir(task), "repo"), target, { recursive: true });
  if (diff) {
    const applied = spawnSync("git", ["apply", "--whitespace=nowarn", diff], { cwd: target, encoding: "utf8" });
    assert.equal(applied.status, 0, `${diff}: ${applied.stderr}`);
  }
  return target;
}

for (const task of TASKS.filter((t) => !only || only.has(t))) {
  const dir = taskDir(task);
  test(`${task}: grader rejects the start`, () => {
    const result = grade(task, solved(task, null));
    assert.equal(result.acceptance, false, result.tail);
  });
  test(`${task}: grader accepts the reference`, () => {
    const result = grade(task, solved(task, join(dir, "reference.diff")));
    assert.equal(result.acceptance, true, result.tail);
  });
  const accepted = join(dir, "hidden/accepted");
  if (existsSync(accepted)) {
    for (const file of readdirSync(accepted).filter((f) => f.endsWith(".diff")).sort()) {
      test(`${task}: grader accepts alternative ${file}`, () => {
        const result = grade(task, solved(task, join(accepted, file)));
        assert.equal(result.acceptance, true, result.tail);
      });
    }
  }
  const partials = join(dir, "hidden/partials");
  if (!task.startsWith("A-") && !task.startsWith("B-") && !task.startsWith("C-") && !task.startsWith("D-")) {
    test(`${task}: has at least two representative wrong or partial fixes`, () => {
      assert.ok(existsSync(partials) && readdirSync(partials).filter((f) => f.endsWith(".diff")).length >= 2);
    });
  }
  if (existsSync(partials)) {
    for (const file of readdirSync(partials).filter((f) => f.endsWith(".diff")).sort()) {
      test(`${task}: grader rejects partial ${file}`, () => {
        const result = grade(task, solved(task, join(partials, file)));
        assert.equal(result.acceptance, false, result.tail);
      });
    }
  }
}
