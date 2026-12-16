// Builds the study arms from the two pinned states, without touching the repositories or the live policy:
//   prev = pi-workbench 314bf0d (umbrella 917d59f) + the global AGENTS.md backed up before the policy change
//   cur  = pi-workbench 6e456d7 (umbrella ccddd55) + the current global AGENTS.md
// Optional attribution arms (only if planned): wbprev-agcur, wbcur-agprev.
//
// node make_arms.mjs <workbench git dir> <out dir> --prev-agents <file> --cur-agents <file>
//
// Each package copy holds operational files only (allowlist); experiments, tests, scripts, patches, .git and grader names
// are excluded and their absence asserted. Writes <out>/arms.json with tree hashes of every package and AGENTS.md.
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { join, relative, resolve } from "node:path";

const [repoArg, outArg, ...rest] = process.argv.slice(2);
const opt = Object.fromEntries(rest.reduce((pairs, value, i, all) => (value.startsWith("--") ? [...pairs, [value.slice(2), all[i + 1]]] : pairs), []));
const repo = resolve(repoArg);
const out = resolve(outArg);
const COMMITS = { prev: "314bf0d", cur: "6e456d7" };
const UMBRELLA = { prev: "917d59f", cur: "ccddd55" };
const ALLOW = ["index.js", "lib", "skills", "vendor", "docs", "catalog.json", "package.json", "LICENSE", "THIRD_PARTY_NOTICES.md", "SKILL.md", "README.md", "astryx"];
const FORBIDDEN = /^(experiments|tests|scripts|patches|\.git)(\/|$)|(^|\/)(hidden|\.git)(\/|$)|reference\.diff$|acceptance\.test\.mjs$|grade\.py$|rubric\.md$/;

const sha = (data) => createHash("sha256").update(data).digest("hex");
function treeHash(root) {
  const hash = createHash("sha256");
  const walk = (dir) => readdirSync(dir).sort().forEach((name) => {
    const path = join(dir, name);
    const st = statSync(path);
    if (st.isDirectory()) walk(path);
    else hash.update(relative(root, path) + "\0").update(readFileSync(path)).update("\0");
  });
  walk(root);
  return hash.digest("hex");
}

mkdirSync(out, { recursive: true });
const packages = {};
for (const [side, commit] of Object.entries(COMMITS)) {
  const snapshot = join(out, `.snapshot-${side}`);
  rmSync(snapshot, { recursive: true, force: true });
  mkdirSync(snapshot, { recursive: true });
  execFileSync("sh", ["-c", `git -C '${repo}' archive ${commit} | tar -x -C '${snapshot}'`]);
  const target = join(out, `wb-${side}`);
  rmSync(target, { recursive: true, force: true });
  mkdirSync(target, { recursive: true });
  for (const entry of ALLOW) if (existsSync(join(snapshot, entry))) cpSync(join(snapshot, entry), join(target, entry), { recursive: true, verbatimSymlinks: true });
  rmSync(snapshot, { recursive: true, force: true });
  const bad = [];
  const walk = (dir) => readdirSync(dir).forEach((name) => {
    const path = join(dir, name);
    const rel = relative(target, path);
    if (FORBIDDEN.test(rel)) bad.push(rel);
    if (statSync(path).isDirectory()) walk(path);
  });
  walk(target);
  if (bad.length) throw new Error(`forbidden files in ${side}: ${bad.slice(0, 5)}`);
  packages[side] = { commit, umbrella: UMBRELLA[side], dir: target, treeHash: treeHash(target) };
}
const agents = {};
for (const side of ["prev", "cur"]) {
  const file = resolve(opt[`${side}-agents`]);
  const target = join(out, `AGENTS-${side}.md`);
  cpSync(file, target);
  agents[side] = { source: file, file: target, sha256: sha(readFileSync(target)) };
}
const arms = {
  prev: { pkg: "prev", agents: "prev", meaning: "Before: Workbench 314bf0d (general workflows auto-listed) + previous global AGENTS.md" },
  cur: { pkg: "cur", agents: "cur", meaning: "After: Workbench 6e456d7 (general workflows opt-in) + current global AGENTS.md" },
  "wbprev-agcur": { pkg: "prev", agents: "cur", meaning: "Attribution: previous Workbench + current AGENTS.md" },
  "wbcur-agprev": { pkg: "cur", agents: "prev", meaning: "Attribution: current Workbench + previous AGENTS.md" },
};
writeFileSync(join(out, "arms.json"), JSON.stringify({ packages, agents, arms }, null, 2) + "\n");
console.log(JSON.stringify({ packages: Object.fromEntries(Object.entries(packages).map(([k, v]) => [k, v.treeHash.slice(0, 12)])), agents: Object.fromEntries(Object.entries(agents).map(([k, v]) => [k, v.sha256.slice(0, 12)])) }));
