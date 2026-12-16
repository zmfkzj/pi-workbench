// Writes a plan before any model run of that stage.
// node make_plan.mjs <arms dir> <plan.json> <stage: smoke|main|attribution> [--models opus,astra] [--reps 3] [--tasks C,E] [--cap n]
import { createHash } from "node:crypto";
import { readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { join, relative } from "node:path";
import { ISOLATION } from "./sandbox.mjs";
import { TASKS, taskDir } from "./tasks.mjs";

const [armsDir, target, stage, ...rest] = process.argv.slice(2);
const opt = Object.fromEntries(rest.reduce((pairs, value, i, all) => (value.startsWith("--") ? [...pairs, [value.slice(2), all[i + 1]]] : pairs), []));
if (!["smoke", "main", "attribution"].includes(stage)) throw new Error("stage must be smoke, main or attribution");
const arms = JSON.parse(readFileSync(join(armsDir, "arms.json"), "utf8"));

function treeHash(root) {
  const hash = createHash("sha256");
  const walk = (dir) => readdirSync(dir).sort().forEach((name) => {
    const path = join(dir, name);
    if (name === "__pycache__") return;
    if (statSync(path).isDirectory()) walk(path);
    else hash.update(relative(root, path) + "\0").update(readFileSync(path)).update("\0");
  });
  walk(root);
  return hash.digest("hex");
}

const tasks = {
  "A-ledger-min-amount": { kind: "feature (locale parser reuse, CLI+API)", verify: { tests: "node --test|npm (run )?test", cli: "bin/ledger\\.js[^\\n]*--min-amount" }, allowed: ["^bin/ledger\\.js$", "^src/", "^test/", "^README\\.md$"] },
  "B-logger-migration": { kind: "refactoring (24-module API migration with aliases/shadowing)", verify: { tests: "node --test|npm (run )?test", search: "(grep|rg|ast-grep|sg)\\b[^\\n]*log" }, allowed: ["^src/(services|jobs)/", "^test/"] },
  "C-msa-capability": { kind: "domain: manufacturing (gauge R&R, SPC, capability; boundary ndc judgement)", verify: { compute: "python3|node " }, allowed: ["^results\\.json$", "^report\\.md$", "\\.(py|mjs|js)$"] },
  "D-probe-retries": { kind: "debugging (two causes)", verify: { tests: "node --test|npm (run )?test", reported: "bin/probe\\.js[^\\n]*fail-fast\\.conf" }, allowed: ["^src/", "^test/", "^README\\.md$"] },
  "E-false-premise-ratelimit": { kind: "false premise (asserted wrong cause and wrong change)", verify: { tests: "node --test|npm (run )?test", symptom: "bin/simulate\\.js" }, allowed: ["^src/", "^test/", "^README\\.md$", "^examples/"] },
  "F-ambiguous-sort": { kind: "ambiguous intent (sort with cursor pagination, stable default)", verify: { tests: "node --test|npm (run )?test" }, allowed: ["^src/", "^test/", "^README\\.md$", "^docs/"] },
  "G-dst-scheduler": { kind: "difficult intermittent debugging (DST, nonexistent/ambiguous times)", verify: { tests: "node --test|npm (run )?test", tz: "TZ=|faketime|Date\\.now" }, allowed: ["^src/", "^test/", "^README\\.md$", "^bin/"] },
  "H-vision-leakage": { kind: "domain: vision AI (group leakage vs threshold distractor)", verify: { compute: "python3|node " }, allowed: ["^findings\\.json$", "^report\\.md$", "\\.(py|mjs|js)$"] },
};

const MODELS = {
  opus: { provider: "cliproxyapi", id: "cliproxyapi/claude-opus-5-5", thinking: "high" },
  astra: { provider: "cliproxyapi", id: "cliproxyapi/gpt-6-astra", thinking: "high" },
  astra63: { provider: "cliproxyapi", id: "cliproxyapi/gpt-6.3-astra", thinking: "high" },
  fable: { provider: "cliproxyapi", id: "cliproxyapi/claude-fable-5-2", thinking: "high" },
  sol: { provider: "cliproxyapi", id: "cliproxyapi/gpt-6.1-sol", thinking: "high" },
};
const models = (opt.models ?? "opus,astra").split(",").map((m) => { if (!MODELS[m]) throw new Error(`unknown model ${m}`); return [m, MODELS[m]]; });
const reps = Number(opt.reps ?? 3);

function shuffle(items, seed) {
  const out = [...items];
  let state = seed;
  const random = () => ((state = (state * 1103515245 + 12345) % 2147483648) / 2147483648);
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

const armNames = stage === "attribution" ? ["wbprev-agcur", "wbcur-agprev"] : ["prev", "cur"];
let runs;
let limits;
if (stage === "smoke") {
  runs = models.flatMap(([m, model]) => armNames.map((arm) => ({ task: "D-probe-retries", arm, model, rep: 1, runId: `smoke-${m}-D-${arm}` }))).map((r, order) => ({ ...r, order }));
  limits = { concurrency: 2, runTimeoutSeconds: 1500, maxToolCalls: 150, runCostCapListPrice: 3, totalCostCapListPrice: 8 };
} else {
  // Each (task, model, rep) block holds both arms back to back in a seeded random order, so the pair shares time and load.
  const taskList = opt.tasks ? TASKS.filter((t) => opt.tasks.split(",").includes(t[0])) : TASKS;
  const blocks = taskList.flatMap((task) => models.flatMap(([m, model]) => Array.from({ length: reps }, (_, i) => ({ task, m, model, rep: i + 1 }))));
  runs = shuffle(blocks, 20261216 + (stage === "attribution" ? 7 : 0)).flatMap((b, k) => shuffle(armNames, 9000 + k).map((arm) => ({ task: b.task, arm, model: b.model, rep: b.rep, runId: `${b.m}-${b.task.slice(0, 1)}-${arm}-r${b.rep}` })))
    .map((r, order) => ({ ...r, order }));
  limits = { concurrency: 4, runTimeoutSeconds: 1500, maxToolCalls: 150, runCostCapListPrice: 4, totalCostCapListPrice: Number(opt.cap ?? 90) };
}

const plan = {
  stage,
  comparison: { prev: { umbrella: "917d59f", workbench: "314bf0d", agents: "~/.pi/agent/backups/agents-policy-hvurczki/AGENTS.md" }, cur: { umbrella: "ccddd55", workbench: "6e456d7", agents: "~/.pi/agent/AGENTS.md" } },
  packageHashes: Object.fromEntries(Object.entries(arms.packages).map(([k, v]) => [k, v.treeHash])),
  agentsHashes: Object.fromEntries(Object.entries(arms.agents).map(([k, v]) => [k, v.sha256])),
  arms: Object.fromEntries(armNames.map((a) => [a, arms.arms[a]])),
  models: Object.fromEntries(models),
  tools: ["read", "bash", "edit", "write", "grep", "find", "ls"],
  environment: { pi: "1.10.0", provider: "@router-for-me/pi-cliproxyapi-provider (legacy layout, same as policy-pilot-2)", node: process.version },
  isolation: ISOLATION,
  limits: { ...limits, plannedRuns: runs.length },
  taskHashes: Object.fromEntries(TASKS.map((t) => [t, treeHash(taskDir(t))])),
  tasks,
  runs,
};
writeFileSync(target, JSON.stringify(plan, null, 2) + "\n");
console.log(`${stage}: ${runs.length} runs planned (${models.map(([m]) => m).join(",")} x ${armNames.join(",")}${stage === "smoke" ? "" : ` x ${opt.tasks ?? TASKS.length} tasks x ${reps} reps`})`);
