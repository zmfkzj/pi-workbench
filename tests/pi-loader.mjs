// Optional real-host integration check. Install Pi separately or set the module path.
import assert from "node:assert/strict";
import { mkdtemp, mkdir, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const hostSpecifier = process.env.PI_WORKBENCH_HOST_MODULE
  ? pathToFileURL(resolve(process.env.PI_WORKBENCH_HOST_MODULE)).href
  : "@earendil-works/pi-coding-agent";
const host = await import(hostSpecifier);
const sandbox = await mkdtemp(join(tmpdir(), "pi-workbench-host-"));
try {
  const cwd = join(sandbox, "project");
  const agentDir = join(sandbox, "agent");
  await mkdir(cwd);
  await mkdir(agentDir);
  const loader = new host.DefaultResourceLoader({
    cwd, agentDir,
    settingsManager: host.SettingsManager.inMemory({ packages: [root] }),
    noPromptTemplates: true, noThemes: true, noContextFiles: true,
  });
  await loader.reload();
  const extensions = loader.getExtensions();
  assert.deepEqual(extensions.errors, []);
  const installed = extensions.extensions.filter((extension) => extension.commands.has("workbench"));
  assert.equal(installed.length, 1, "Exactly one Workbench extension must register.");
  assert(installed[0].handlers.has("context"), "Profile guidance is projected per request through the context event.");
  assert(installed[0].handlers.has("before_agent_start"));
  // One-shot selections ride on the user's own input; branch changes and runtime ends drop them; Tab completion wraps at session start.
  for (const event of ["input", "session_start", "session_tree", "session_shutdown"]) assert(installed[0].handlers.has(event), event);
  // Command output records (session entries) and the one-shot message have their own transcript renderers.
  assert.deepEqual([...(installed[0].entryRenderers?.keys() ?? [])], ["pi-workbench.command-output"]);
  assert.deepEqual([...installed[0].messageRenderers.keys()], ["pi-workbench.selected-skill"]);
  // The registered /workbench callback itself (not only the pure function) completes arguments from the catalog.
  const complete = installed[0].commands.get("workbench").getArgumentCompletions;
  assert.equal(typeof complete, "function", "/workbench completes arguments.");
  const values = async (prefix) => (await complete(prefix))?.map((item) => item.value) ?? null;
  assert.deepEqual(await values("u"), ["use "]);
  assert.deepEqual(await values("use co"), ["use coding"]);
  assert.deepEqual(await values("list ga"), ["list game"]);
  assert.deepEqual(await values("skill ponytail-r"), ["skill ponytail-review"]);
  assert.deepEqual(await values("skill 5w"), ["skill 5why-root-cause"]);
  assert.deepEqual(await values("skill 8d-r"), ["skill 8d-report-writing"]);
  assert.deepEqual(await values("use res"), ["use research"]);
  assert.deepEqual(await values("use vid"), ["use video"]);
  assert.deepEqual(await values("skill runway"), ["skill runway-video"]);
  assert.deepEqual(await values("list res"), ["list research"]);
  assert.deepEqual(await values("skill hypothesis-g"), ["skill hypothesis-generation"]);
  for (const id of ['exploratory-data-analysis', 'uncertainty-and-units', 'analytical-method-validation']) {
    assert.deepEqual(await values(`skill ${id.slice(0, -2)}`), [`skill ${id}`]);
  }
  assert.equal(await complete("skill scanpy"), null, "Specialists outside the catalog are reached through the research index, not as ids.");
  assert.equal(await complete("use coding "), null);
  assert.deepEqual(await values("c"), ["cancel"]);
  assert.equal(await complete("cancel "), null, "Nothing is pending in a fresh runtime.");
  const skills = loader.getSkills();
  assert.deepEqual(skills.diagnostics, []);
  const manual = ["wb-analysis", "wb-coding", "wb-requirements"];
  const expected = [...manual, "wb-devtools", "wb-game", "wb-manufacturing", "wb-promo", "wb-research", "wb-video", "wb-vision"].sort();
  assert.deepEqual(skills.skills.map((skill) => skill.name).sort(), expected, "Only native commands, not vendor skills");
  assert.deepEqual(skills.skills.filter(s => s.disableModelInvocation).map(s => s.name).sort(), manual);
  assert(skills.skills.every((skill) => skill.filePath.startsWith(join(root, "skills"))));
  assert(!skills.skills.some((skill) => skill.filePath.includes(`${join(root, "vendor")}`)), "No vendor skill is discovered natively.");
  const research = skills.skills.find((skill) => skill.name === "wb-research");
  assert.equal(research.filePath, join(root, "skills", "wb-research", "SKILL.md"));
  assert.match(research.description, /연구·학술/);
  // The generated routing descriptions load without length or format diagnostics (checked above) and name the requests they cover.
  assert.match(skills.skills.find((skill) => skill.name === "wb-manufacturing").description, /5-Why·Is\/Is-Not·Fishbone/);
  assert(skills.skills.every((skill) => skill.description.length <= 1024));
  console.log(JSON.stringify({ ok: true, hostModule: hostSpecifier, registeredCommands: ["workbench"], handlers: [...installed[0].handlers.keys()], entryRenderers: [...installed[0].entryRenderers.keys()], argumentCompletion: true, discoveredSkills: expected, extensionErrors: 0, skillDiagnostics: 0 }, null, 2));
} finally {
  await rm(sandbox, { recursive: true, force: true });
}
