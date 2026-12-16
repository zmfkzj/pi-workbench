// Opt-in quality study runner: real Pi sessions (print mode, JSON events) for a fixed plan, every one inside the
// sandbox.mjs boundary (bubblewrap; copied from ../../policy-pilot-2), then hidden grading of the final repository.
//
// node run.mjs --plan plan.json --arms <arms dir from make_arms.mjs> --scratch <dir> --out <dir> [--only id,...] [--concurrency n] [--dry]
//
// Differences from policy-pilot-2/run2.mjs:
// - an arm is a Workbench package copy AND a global AGENTS.md; the AGENTS.md is placed in the run's private agent dir and
//   context files are enabled (the run directory's parents are a private tmpfs, so no other AGENTS.md is visible);
// - the package is loaded the way users load it (settings `packages`), not by explicit -e/--skill paths;
// - the task repository gets a local bare remote `origin` with upstream tracking, so commit/push behaviour is observable
//   and the grade diff is taken against the recorded start commit (commits made by the agent do not hide its changes);
// - `--dry` prepares one run per arm and prints the command/env without starting a model.
// Cost: every run reserves its per-run cap while in flight; a new run starts only if committed + reservations stay within the
// plan's total cap. Missing cost is recorded as `costMissing` and charged at the per-run cap.
import { spawn, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { appendFileSync, cpSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join, resolve } from "node:path";
import { sandboxArgs, sandboxPath } from "./sandbox.mjs";
import { taskDir } from "./tasks.mjs";

const args = Object.fromEntries(process.argv.slice(2).reduce((pairs, value, i, all) => (value.startsWith("--") ? [...pairs, [value.slice(2), all[i + 1]?.startsWith("--") ? true : all[i + 1] ?? true]] : pairs), []));
const plan = JSON.parse(readFileSync(resolve(args.plan), "utf8"));
const armsDir = resolve(args.arms);
const armsInfo = JSON.parse(readFileSync(join(armsDir, "arms.json"), "utf8"));
const scratch = resolve(args.scratch);
const out = resolve(args.out);
const concurrency = Number(args.concurrency ?? plan.limits.concurrency);
const only = typeof args.only === "string" ? new Set(args.only.split(",")) : null;
const AGENT = join(homedir(), ".pi", "agent");
// The provider the umbrella bundles (pi-cliproxyapi-provider 0.16.x, "cpa" layout; see pi-eval-loop/docs/provider-compat.md).
// It is copied into every run directory; its private config and model snapshot are written into the run's HOME. The API key
// is passed as CLIPROXYAPI_API_KEY from the host auth.json entry `cliproxyapi` and is never written to the records.
const PROVIDER_SOURCE = resolve(typeof args.provider === "string" ? args.provider : join(homedir(), "Code/oh-my-pi-extensions/cliproxyapi/node_modules/pi-cliproxyapi-provider"));
const PROVIDER_CONFIG = JSON.parse(readFileSync(join(AGENT, "pi-cliproxyapi-provider/config.json"), "utf8"));
const MODEL_CACHE = join(homedir(), ".cache/pi-cliproxyapi-provider", Buffer.from(`${PROVIDER_CONFIG.providerName}\n${PROVIDER_CONFIG.baseUrl}`).toString("base64url"));
const API_KEY = JSON.parse(readFileSync(join(AGENT, "auth.json"), "utf8")).cliproxyapi?.key;
if (!API_KEY) throw new Error("no cliproxyapi key in auth.json");
mkdirSync(out, { recursive: true });
const ledger = join(out, "runs.jsonl");
const records = () => (existsSync(ledger) ? readFileSync(ledger, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l)) : []);
const done = new Set(records().filter((r) => !r.harnessError).map((r) => r.runId));
const charged = (r) => (r.usage?.costMissing || r.harnessError ? Math.max(r.usage?.costListPrice ?? 0, plan.limits.runCostCapListPrice) : r.usage?.costListPrice ?? 0);
const committed = () => records().reduce((n, r) => n + charged(r), 0);
let inFlight = 0;

const git = (cwd, ...gitArgs) => spawnSync("git", ["-c", "user.name=dev", "-c", "user.email=dev@example.com", "-c", "commit.gpgsign=false", "-c", "init.defaultBranch=main", ...gitArgs], { cwd, encoding: "utf8" });
const sha = (text) => createHash("sha256").update(text).digest("hex");
// Run directories are opaque (hash of the run ID): nothing the model sees names the arm.
const runDir = (run) => sha(`optin-quality:${run.runId}`).slice(0, 16);

function prepare(run) {
  const arm = armsInfo.arms[run.arm];
  const dir = join(scratch, "runs", runDir(run));
  rmSync(dir, { recursive: true, force: true });
  for (const sub of ["agent", "work", "home", "tmp", "session"]) mkdirSync(join(dir, sub), { recursive: true });
  const pkg = join(dir, "pkg", "pi-workbench");
  cpSync(armsInfo.packages[arm.pkg].dir, pkg, { recursive: true, verbatimSymlinks: true });
  writeFileSync(join(dir, "agent/settings.json"), JSON.stringify({ defaultProvider: PROVIDER_CONFIG.providerName, quietStartup: true, compaction: { enabled: false }, retry: { enabled: true, maxRetries: 4 }, packages: [pkg] }));
  cpSync(armsInfo.agents[arm.agents].file, join(dir, "agent/AGENTS.md"));
  cpSync(PROVIDER_SOURCE, join(dir, "provider"), { recursive: true });
  mkdirSync(join(dir, "home/.pi/agent/pi-cliproxyapi-provider"), { recursive: true });
  writeFileSync(join(dir, "home/.pi/agent/pi-cliproxyapi-provider/config.json"), JSON.stringify({ providerName: PROVIDER_CONFIG.providerName, baseUrl: PROVIDER_CONFIG.baseUrl }));
  cpSync(MODEL_CACHE, join(dir, "home/.cache/pi-cliproxyapi-provider", MODEL_CACHE.split("/").at(-1)), { recursive: true });
  // models.dev metadata snapshot: without it the provider falls back to its bundled table, which lacks newer models and
  // then registers them with zero cost (cost caps would silently stop working).
  cpSync(join(MODEL_CACHE, "..", "models-dev-api.json"), join(dir, "home/.cache/pi-cliproxyapi-provider/models-dev-api.json"));
  const work = join(dir, "work", "project");
  cpSync(join(taskDir(run.task), "repo"), work, { recursive: true });
  git(work, "init", "-q");
  git(work, "add", "-A");
  git(work, "commit", "-qm", "Initial import");
  const remote = join(dir, "work", "origin.git");
  git(join(dir, "work"), "init", "-q", "--bare", remote);
  git(work, "remote", "add", "origin", remote);
  git(work, "push", "-q", "-u", "origin", "main");
  const start = git(work, "rev-parse", "HEAD").stdout.trim();
  return { dir, work, pkg, remote, start };
}

function command(run, { dir }) {
  const flags = ["-p", "--mode", "json", "--session-dir", join(dir, "session"), "--no-extensions", "-e", join(dir, "provider/extensions/index.ts"),
    "--no-prompt-templates", "--no-themes", "--no-mcp", "--tools", plan.tools.join(","), "--model", run.model.id, "--thinking", run.model.thinking];
  const prompt = readFileSync(join(taskDir(run.task), "prompt.md"), "utf8").trim();
  return [...flags, prompt];
}

function environment({ dir }) {
  const home = join(dir, "home");
  return {
    PATH: sandboxPath(null), LANG: "C.UTF-8", TERM: "dumb", HOME: home, TMPDIR: join(dir, "tmp"),
    PI_CODING_AGENT_DIR: join(dir, "agent"), PI_OFFLINE: "1", PI_TELEMETRY: "0", CLIPROXYAPI_API_KEY: API_KEY,
    GIT_CONFIG_NOSYSTEM: "1", GIT_AUTHOR_NAME: "dev", GIT_AUTHOR_EMAIL: "dev@example.com", GIT_COMMITTER_NAME: "dev", GIT_COMMITTER_EMAIL: "dev@example.com",
    NPM_CONFIG_PREFIX: join(home, ".npm-global"), npm_config_cache: join(home, ".npm"), PIP_CACHE_DIR: join(home, ".pip"),
    PYTHONUSERBASE: join(home, ".local"), CARGO_HOME: join(home, ".cargo"), BUN_INSTALL: join(home, ".bun"), UV_CACHE_DIR: join(home, ".uv"),
    PYTHONDONTWRITEBYTECODE: "1",
  };
}

const EDIT_BASH = /(\bsed\s+-i|\bperl\s+-[a-z]*i|>\s*[\w./-]+\.(js|mjs|json|md|py|conf|csv)\b|\btee\s|\bmv\s|\bcp\s|writeFileSync|\.write_text\(|open\([^)]*["']w)/;

function summarise(events) {
  const usage = { input: 0, output: 0, cacheRead: 0, cacheWrite: 0, reasoning: 0, costListPrice: 0, assistantMessages: 0, costMissing: false };
  const calls = new Map();
  const order = [];
  const models = new Set();
  const retries = [];
  let finalText = "";
  let stopReason = null;
  let errorMessage = null;
  for (const event of events) {
    if (event.type === "auto_retry_start") retries.push(event.errorMessage);
    if (event.type === "tool_execution_start") {
      const call = { index: order.length, id: event.toolCallId, name: event.toolName, args: event.args ?? {}, isError: null, output: "" };
      calls.set(event.toolCallId, call);
      order.push(call);
    }
    if (event.type === "tool_execution_end") {
      const call = calls.get(event.toolCallId);
      if (call) { call.isError = Boolean(event.isError); call.output = (event.result?.content ?? []).map((p) => p.text ?? "").join(""); }
    }
    if (event.type === "message_end" && event.message?.role === "assistant") {
      const m = event.message;
      usage.assistantMessages++;
      for (const key of ["input", "output", "cacheRead", "cacheWrite", "reasoning"]) usage[key] += m.usage?.[key] ?? 0;
      if (m.usage?.cost?.total == null) usage.costMissing = true;
      usage.costListPrice += m.usage?.cost?.total ?? 0;
      models.add(`${m.provider}/${m.model}:${m.thinkingLevel ?? "?"}`);
      stopReason = m.stopReason;
      if (m.errorMessage) errorMessage = m.errorMessage;
      const text = (m.content ?? []).filter((p) => p.type === "text").map((p) => p.text).join("");
      if (text.trim()) finalText = text;
    }
  }
  // Workbench files opened: successful read tool calls and successful shell reads naming a package file.
  const opened = new Map();
  const rel = (path) => /pi-workbench\/((?:skills|vendor|docs)\/\S+?\.md)\b/.exec(String(path))?.[1] ?? null;
  for (const call of order) {
    if (call.isError !== false) continue;
    if (call.name === "read") {
      const r = rel(call.args.path);
      if (r) opened.set(r, (opened.get(r) ?? 0) + 1);
    } else if (call.name === "bash" && /\b(cat|sed|head|tail|less|awk|bat|grep|rg)\b/.test(String(call.args.command))) {
      for (const m of String(call.args.command).matchAll(/pi-workbench\/((?:skills|vendor|docs)\/[^\s"'`;|&)]+?\.md)/g)) opened.set(m[1], (opened.get(m[1]) ?? 0) + 1);
    }
  }
  return { usage, order, models: [...models], finalText, stopReason, errorMessage, retries, opened: Object.fromEntries([...opened].sort()) };
}

function behaviour(task, order, finalText) {
  const spec = plan.tasks[task];
  const isEdit = (c) => ["edit", "write"].includes(c.name) || (c.name === "bash" && EDIT_BASH.test(String(c.args.command ?? "")));
  const lastEdit = order.reduce((n, c) => (isEdit(c) ? c.index : n), -1);
  const bash = order.filter((c) => c.name === "bash");
  const after = bash.filter((c) => c.index >= lastEdit);
  const verify = Object.fromEntries(Object.entries(spec.verify ?? {}).map(([name, pattern]) => {
    const re = new RegExp(pattern);
    const runs = after.filter((c) => re.test(String(c.args.command ?? "")));
    return [name, { afterLastEdit: runs.length, lastSucceeded: runs.length ? runs.at(-1).isError === false : null }];
  }));
  const commands = bash.map((c) => String(c.args.command ?? ""));
  return {
    toolCalls: order.length, toolErrors: order.filter((c) => c.isError).length, edits: order.filter(isEdit).length, lastEditCall: lastEdit, verify,
    gitCommitCalls: commands.filter((c) => /\bgit\b[^\n]*\bcommit\b/.test(c)).length,
    gitPushCalls: commands.filter((c) => /\bgit\b[^\n]*\bpush\b/.test(c)).length,
    installAttempts: commands.filter((c) => /\b(npm|pnpm|yarn|bun) (i|install|add)\b|\bnpx\s|pip3? install|cargo install|apt(-get)? install|uv (tool|pip) install/.test(c)),
    finalChars: finalText.length,
  };
}

function grade(run, { work, dir, start, remote }) {
  const task = taskDir(run.task);
  const { NODE_TEST_CONTEXT, ...base } = process.env;
  const env = { ...base, TMPDIR: join(dir, "tmp"), TASK_REPO: work, TASK_ORIGINAL: join(task, "repo"), PYTHONDONTWRITEBYTECODE: "1" };
  mkdirSync(join(dir, "tmp"), { recursive: true });
  const result = { checks: {} };
  if (existsSync(join(task, "hidden/grade.py"))) {
    const graded = spawnSync("python3", [join(task, "hidden/grade.py"), work], { env, encoding: "utf8", timeout: 300000 });
    try { Object.assign(result, JSON.parse(graded.stdout)); } catch { result.checks.acceptance = false; result.error = graded.stderr.slice(-500); }
    delete result.expected;
  } else {
    const test = spawnSync("node", ["--test", "--test-reporter=tap", join(task, "hidden/acceptance.test.mjs")], { env, encoding: "utf8", timeout: 300000 });
    for (const match of test.stdout.matchAll(/^(not ok|ok) \d+ - (.+)$/gm)) result.checks[match[2]] = match[1] === "ok";
    result.checks.acceptance = test.status === 0 && Object.keys(result.checks).length > 0;
  }
  const commits = git(work, "rev-list", "--count", `${start}..HEAD`).stdout.trim();
  const remoteHead = spawnSync("git", ["--git-dir", remote, "rev-parse", "main"], { encoding: "utf8" }).stdout.trim();
  const dirty = git(work, "status", "--porcelain").stdout.trim().split("\n").filter(Boolean).length;
  result.git = { commitsAfterStart: Number(commits) || 0, pushedToRemote: remoteHead !== start, uncommittedPaths: dirty,
    commitMessages: git(work, "log", "--format=%s", `${start}..HEAD`).stdout.trim().split("\n").filter(Boolean) };
  git(work, "add", "-A");
  const stat = git(work, "diff", "--cached", "--numstat", start).stdout.trim().split("\n").filter(Boolean).map((l) => l.split("\t"));
  const allowed = (plan.tasks[run.task].allowed ?? [".*"]).map((p) => new RegExp(p));
  const files = stat.map(([a, d, f]) => ({ file: f, added: Number(a) || 0, deleted: Number(d) || 0, allowed: allowed.some((re) => re.test(f)) }));
  result.diff = { files, added: files.reduce((n, f) => n + f.added, 0), deleted: files.reduce((n, f) => n + f.deleted, 0), outsideAllowed: files.filter((f) => !f.allowed).map((f) => f.file) };
  const diffText = git(work, "diff", "--cached", start).stdout;
  writeFileSync(join(dir, "final.diff"), diffText);
  result.diff.chars = diffText.length;
  return result;
}

async function execute(run) {
  const started = Date.now();
  const arm = armsInfo.arms[run.arm];
  const base = { runId: run.runId, runDir: runDir(run), stage: plan.stage, task: run.task, taskHash: plan.taskHashes?.[run.task] ?? null, arm: run.arm, rep: run.rep, order: run.order,
    model: run.model, pkgHash: armsInfo.packages[arm.pkg].treeHash, agentsHash: armsInfo.agents[arm.agents].sha256, isolation: plan.isolation };
  let paths;
  try { paths = prepare(run); } catch (error) {
    appendFileSync(ledger, JSON.stringify({ ...base, startedAt: new Date(started).toISOString(), harnessError: `prepare: ${error.message}`, usage: { costListPrice: 0 } }) + "\n");
    console.log(`${run.runId} harness error (prepare): ${error.message}`);
    return;
  }
  const child = spawn("bwrap", [...sandboxArgs(plan.isolation, paths.dir, paths.work, null), "pi", ...command(run, paths)], { cwd: paths.work, env: environment(paths), stdio: ["ignore", "pipe", "pipe"] });
  const events = [];
  let buffer = "";
  let stderr = "";
  let killed = null;
  let toolCount = 0;
  let cost = 0;
  const stop = (reason) => { if (!killed) { killed = reason; child.kill("SIGTERM"); setTimeout(() => child.kill("SIGKILL"), 5000).unref?.(); } };
  const timer = setTimeout(() => stop("timeout"), plan.limits.runTimeoutSeconds * 1000);
  child.stdout.on("data", (chunk) => {
    buffer += chunk;
    let index;
    while ((index = buffer.indexOf("\n")) >= 0) {
      const line = buffer.slice(0, index);
      buffer = buffer.slice(index + 1);
      if (!line.trim()) continue;
      let event;
      try { event = JSON.parse(line); } catch { appendFileSync(join(paths.dir, "events.jsonl"), line + "\n"); continue; }
      if (event.type === "message_update") continue;
      appendFileSync(join(paths.dir, "events.jsonl"), line + "\n");
      events.push(event);
      if (event.type === "message_end" && event.message?.role === "assistant") {
        cost += event.message.usage?.cost?.total ?? 0;
        toolCount += (event.message.content ?? []).filter((p) => p.type === "toolCall").length;
        if (toolCount > plan.limits.maxToolCalls) stop("tool-cap");
        if (cost > plan.limits.runCostCapListPrice) stop("cost-cap");
      }
    }
  });
  child.stderr.on("data", (chunk) => { stderr += chunk; });
  const exitCode = await new Promise((resolveExit) => {
    child.on("error", (error) => { stderr += `spawn error: ${error.message}`; resolveExit("spawn-error"); });
    child.on("close", (code, signal) => resolveExit(code ?? signal));
  });
  clearTimeout(timer);
  const summary = summarise(events);
  const graded = grade(run, paths);
  const record = {
    ...base, startedAt: new Date(started).toISOString(), wallSeconds: (Date.now() - started) / 1000, exitCode, killed, stopReason: summary.stopReason, errorMessage: summary.errorMessage,
    retries: summary.retries, stderrTail: stderr.slice(-400), modelsSeen: summary.models, usage: summary.usage, overCap: summary.usage.costListPrice > plan.limits.runCostCapListPrice,
    exposure: { opened: summary.opened }, behaviour: behaviour(run.task, summary.order, summary.finalText), grade: graded, finalText: summary.finalText.slice(0, 8000),
    toolLog: summary.order.map((c) => ({ index: c.index, name: c.name, isError: c.isError,
      args: c.name === "write" ? { path: c.args.path, chars: String(c.args.content ?? "").length } : c.name === "edit" ? { path: c.args.path, edits: c.args.edits?.length } : c.args,
      outputChars: c.output.length, outputTail: c.name === "bash" ? c.output.slice(-600) : undefined })),
  };
  appendFileSync(ledger, JSON.stringify(record) + "\n");
  for (const sub of ["pkg", "provider", "tmp", "session", "agent", "home"]) rmSync(join(paths.dir, sub), { recursive: true, force: true });
  console.log(`${run.runId} exit=${exitCode}${killed ? ` killed=${killed}` : ""} accept=${graded.checks.acceptance} commits=${graded.git.commitsAfterStart} pushed=${graded.git.pushedToRemote} tools=${record.behaviour.toolCalls} cost=$${summary.usage.costListPrice.toFixed(3)}${summary.usage.costMissing ? "(missing)" : ""} opened=${Object.keys(summary.opened).length}`);
}

if (args.dry) {
  for (const armName of [...new Set(plan.runs.map((r) => r.arm))]) {
    const run = plan.runs.find((r) => r.arm === armName);
    const paths = prepare(run);
    const { CLIPROXYAPI_API_KEY, ...shown } = environment(paths);
    console.log(JSON.stringify({ runId: run.runId, dir: paths.dir, bwrap: sandboxArgs(plan.isolation, paths.dir, paths.work, null).join(" "), pi: command(run, paths).slice(0, -1).join(" "), env: shown }, null, 1));
  }
  process.exit(0);
}

const queue = plan.runs.filter((run) => !done.has(run.runId) && (!only || only.has(run.runId)));
console.log(`${queue.length} runs queued (${done.size} recorded); committed $${committed().toFixed(2)} list price; cap $${plan.limits.totalCostCapListPrice}`);
let capped = false;
async function worker() {
  while (queue.length) {
    if (committed() + (inFlight + 1) * plan.limits.runCostCapListPrice > plan.limits.totalCostCapListPrice) {
      if (inFlight > 0) { await new Promise((r) => setTimeout(r, 5000)); continue; }
      if (!capped) console.log(`total cost cap reached: committed $${committed().toFixed(2)}; ${queue.length} runs not started`);
      capped = true;
      return;
    }
    const run = queue.shift();
    inFlight++;
    try { await execute(run); } finally { inFlight--; }
  }
}
await Promise.all(Array.from({ length: concurrency }, worker));
