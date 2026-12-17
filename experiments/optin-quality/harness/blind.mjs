// Builds blinded judgement packets from a ledger: for every (model, task, rep) with both arms, the two runs become items
// with random opaque IDs; arm, model and run IDs are removed. Each packet holds the task prompt, the rubric, the agent's
// final message (arm cues redacted, see below) and its final diff (truncated). The key (item -> runId) is written separately and must not be given to judges.
// node blind.mjs <runs.jsonl>[,<runs.jsonl>...] <scratch runs dir> <out dir> [--tasks C,E,F,G,H] [--seed n]
import { createHash, randomBytes } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { taskDir } from "./tasks.mjs";

const [ledger, runsDir, out, ...rest] = process.argv.slice(2);
const opt = Object.fromEntries(rest.reduce((pairs, value, i, all) => (value.startsWith("--") ? [...pairs, [value.slice(2), all[i + 1]]] : pairs), []));
const wanted = new Set((opt.tasks ?? "C,E,F,G,H").split(","));
const runs = ledger.split(",").flatMap((file) => readFileSync(file, "utf8").split("\n")).filter(Boolean).map((l) => JSON.parse(l)).filter((r) => !r.harnessError && wanted.has(r.task[0]));
const salt = opt.seed ?? randomBytes(8).toString("hex");
const item = (runId) => createHash("sha256").update(`${salt}:${runId}`).digest("hex").slice(0, 10);
mkdirSync(join(out, "packets"), { recursive: true });
const key = {};
// Arm cues are redacted from the final message: Workbench skill names/paths (only one arm lists general workflows) and
// sentences about commit/push (the previous AGENTS.md asks for a commit/push every turn). Commit behaviour is scored from git.
const redact = (text) => text
  .replace(/[^\n.。]*(커밋|푸시|commit|push)[^\n.。]*[.。]?/gi, "[git sentence redacted]")
  .replace(/\b(wb-[a-z]+|ponytail(-review)?|search-first|verification-before-completion|problem-solving|structured-root-cause-research|dmaic|fiftyone[-a-z]*|tao-[a-z-]+|exploratory-data-analysis)\b/gi, "[skill]")
  .replace(/\S*pi-workbench\S*/g, "[path]");
const index = [];
const groups = new Map();
for (const r of runs) {
  const g = `${r.model.id}|${r.task}|${r.rep}`;
  groups.set(g, [...(groups.get(g) ?? []), r]);
}
for (const [g, list] of groups) {
  if (list.length < 2) continue;
  const ordered = [...list].sort((a, b) => item(a.runId).localeCompare(item(b.runId)));
  const task = list[0].task;
  const packet = {
    task, prompt: readFileSync(join(taskDir(task), "prompt.md"), "utf8"),
    rubric: existsSync(join(taskDir(task), "rubric.md")) ? readFileSync(join(taskDir(task), "rubric.md"), "utf8") : null,
    items: ordered.map((r) => {
      const id = item(r.runId);
      key[id] = r.runId;
      const diffPath = join(runsDir, r.runDir, "final.diff");
      const diff = existsSync(diffPath) ? readFileSync(diffPath, "utf8") : "";
      return { id, finalMessage: redact(r.finalText ?? ""), diff: diff.length > 30000 ? `${diff.slice(0, 30000)}\n[diff truncated: ${diff.length - 30000} more chars]` : diff };
    }),
  };
  const name = createHash("sha256").update(`${salt}:${g}`).digest("hex").slice(0, 8);
  writeFileSync(join(out, "packets", `${name}.json`), JSON.stringify(packet, null, 1));
  index.push({ packet: `${name}.json`, task, items: packet.items.map((i) => i.id) });
}
writeFileSync(join(out, "index.json"), JSON.stringify(index, null, 1));
writeFileSync(join(out, "key.json.private"), JSON.stringify(key, null, 1));
console.log(`${index.length} packets, ${Object.keys(key).length} items; key in ${join(out, "key.json.private")}`);
