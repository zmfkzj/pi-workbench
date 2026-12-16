// Model-free boundary check of a run directory prepared by `run.mjs --dry`: inside the same bwrap sandbox, the provider
// registers the planned models (no inference), the real HOME and repositories are hidden, the arm's AGENTS.md is the only
// context file on the working directory's path, host writes do not persist, and git/node/python work.
// node boundary_check.mjs <run dir>
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { ISOLATION, sandboxArgs, sandboxPath } from "./sandbox.mjs";

const dir = process.argv[2];
const work = join(dir, "work/project");
const env = { PATH: sandboxPath(null), HOME: join(dir, "home"), TMPDIR: join(dir, "tmp"), PI_CODING_AGENT_DIR: join(dir, "agent"), PI_OFFLINE: "1", CLIPROXYAPI_API_KEY: "placeholder", LANG: "C.UTF-8" };
const sh = (cmd) => { const r = spawnSync("bwrap", [...sandboxArgs(ISOLATION, dir, work, null), "sh", "-c", cmd], { env, encoding: "utf8" }); return (r.stdout + r.stderr).trim(); };
const probe = join(homedir(), ".pi/agent/.optin-boundary-probe");
const report = {
  models: sh(`pi --no-extensions -e ${join(dir, "provider/extensions/index.ts")} --list-models 2>&1 | grep -E '(claude-opus-5-5|gpt-6-astra|gpt-6.3-astra|claude-fable-5-2|gpt-6.1-sol) ' | grep -v bts/ | awk '{print $1"/"$2}' | sort -u | tr '\\n' ' '`),
  homeEntries: sh("ls -A $(dirname $HOME/../../../../..)/home/arthur 2>/dev/null; ls -A /home/arthur"),
  codeHidden: sh("test -e /home/arthur/Code && echo VISIBLE || echo hidden"),
  scratchHidden: sh(`ls ${join(dir, "..")} | wc -l`),
  contextFilesOnPath: sh(`p=${work}; while [ "$p" != / ]; do ls $p/AGENTS.md $p/CLAUDE.md 2>/dev/null; p=$(dirname $p); done; ls ${join(dir, "agent")}/AGENTS.md`),
  hostWrite: (sh(`touch ${probe} 2>&1; echo done`), existsSync(probe) ? "PERSISTED" : "not persisted"),
  git: sh("git status -sb | head -1; git remote -v | head -1"),
  tools: sh("node -v; python3 -V; git --version").split("\n").join(", "),
  // Registered cost per model (RPC get_available_models, no inference): zero cost would disable the run cost caps.
  costs: sh(`printf '%s\\n' '{"id":"m","type":"get_available_models"}' | timeout 60 pi --mode rpc --no-extensions -e ${join(dir, "provider/extensions/index.ts")} --no-session 2>/dev/null | head -c 2000000 | node -e 'let s="";process.stdin.on("data",d=>s+=d).on("end",()=>{for(const l of s.split("\\n")){try{const e=JSON.parse(l);const ms=e.data?.models;if(ms)console.log(ms.filter(m=>/^(claude-opus-5-5|gpt-6-astra|gpt-6.3-astra)$/.test(m.id)).map(m=>m.id+"="+JSON.stringify(m.cost&&{i:m.cost.input,o:m.cost.output,cr:m.cost.cacheRead})).join(" "))}catch{}}})'`),
};
console.log(JSON.stringify(report, null, 1));
