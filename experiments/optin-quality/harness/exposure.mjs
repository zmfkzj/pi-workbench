// Offline exposure check (no network, no paid model): what the model receives in each arm of the opt-in quality study.
// Loads one Workbench package copy and one global AGENTS.md into a real Pi host session with a scripted (faux) model and
// records the system prompt of the first request for a few prompts.
//
// node exposure.mjs --arm prev=<pkg dir>:<AGENTS.md> --arm cur=<pkg dir>:<AGENTS.md> [--out exposure.json]
import { createHash } from "node:crypto";
import { mkdtemp, mkdir, copyFile, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { host, ai } from "../../../tests/pi-host.mjs";

const argv = process.argv.slice(2);
const arms = [];
let out = null;
for (let i = 0; i < argv.length; i++) {
  if (argv[i] === "--arm") { const [name, rest] = argv[++i].split("="); const [pkg, agents] = rest.split(":"); arms.push({ name, pkg: resolve(pkg), agents: resolve(agents) }); }
  if (argv[i] === "--out") out = resolve(argv[++i]);
}
const PROMPTS = [
  "Fix the failing retry count in src/probe.js",
  "요구사항이 애매한데 내보내기 기능을 추가해줘",
  "Gauge R&R 결과로 Measure 단계 판단을 해줘",
];
const sha = (text) => createHash("sha256").update(text).digest("hex");
const sandbox = await mkdtemp(join(tmpdir(), "optin-exposure-"));
const result = {};
let n = 0;
for (const arm of arms) {
  result[arm.name] = { pkg: arm.pkg, prompts: {} };
  for (const prompt of PROMPTS) {
    n++;
    const cwd = join(sandbox, `project-${n}`);
    const agentDir = join(sandbox, `agent-${n}`);
    await mkdir(cwd);
    await mkdir(agentDir);
    await copyFile(arm.agents, join(agentDir, "AGENTS.md"));
    const settingsManager = host.SettingsManager.inMemory({ packages: [arm.pkg], compaction: { enabled: false } });
    const resourceLoader = new host.DefaultResourceLoader({ cwd, agentDir, settingsManager, noPromptTemplates: true, noThemes: true, noContextFiles: false });
    await resourceLoader.reload();
    const faux = ai.fauxProvider({ provider: `optin-faux-${n}` });
    const requests = [];
    faux.setResponses([async (context) => { requests.push(context); return ai.fauxAssistantMessage("ok"); }]);
    const runtime = await host.ModelRuntime.create({ credentials: new ai.InMemoryCredentialStore(), modelsPath: null, refreshOnCreate: false });
    runtime.registerNativeProvider(faux.provider);
    const model = runtime.getModel(faux.provider.id, faux.getModel().id);
    const { session } = await host.createAgentSession({ cwd, agentDir, modelRuntime: runtime, model, thinkingLevel: "off", resourceLoader, settingsManager, sessionManager: host.SessionManager.inMemory(cwd) });
    await session.bindExtensions({ uiContext: { notify: () => {} }, mode: "print" });
    await session.prompt(prompt);
    const system = ai.getCurrentSystemPrompt(requests[0]?.messages ?? []) ?? "";
    const skills = [...system.matchAll(/<skill>\s*<name>([^<]+)<\/name>\s*<description>([^<]*)<\/description>/g)].map((m) => ({ name: m[1], descriptionChars: m[2].length }));
    result[arm.name].prompts[prompt] = {
      systemChars: system.length, systemSha256: sha(system), skills,
      agentsIncluded: system.includes((await import("node:fs")).readFileSync(arm.agents, "utf8").trim().split("\n")[0]),
      userMessages: (requests[0]?.messages ?? []).filter((m) => m.role === "user").length,
    };
    result[arm.name].system = system;
    session.dispose?.();
  }
}
const summary = Object.fromEntries(Object.entries(result).map(([name, r]) => [name, Object.fromEntries(Object.entries(r.prompts).map(([p, v]) => [p, { systemChars: v.systemChars, skills: v.skills.map((s) => s.name).join(","), agentsIncluded: v.agentsIncluded, messages: v.userMessages }]))]));
console.log(JSON.stringify(summary, null, 2));
if (out) await writeFile(out, JSON.stringify(result, null, 2));
