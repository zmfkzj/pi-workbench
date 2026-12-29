// Routing metadata: manual workflows and discoverable reference indexes stay within Pi's limits, the four
// Quality-Engineering child skills (Is/Is-Not, 5-Why, Fishbone, 8D report writing) are catalog entries with the same
// discovery and explicit-selection paths as the other bundled skills, and the representative requests in
// tests/routing-requests.json map onto routing wording and catalog membership.
// These are structural checks of metadata only; they do not measure which skill a model actually selects
// (see experiments/routing-selection for that measurement).
import assert from "node:assert/strict";
import { readFile, readdir } from "node:fs/promises";
import { join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { completeWorkbenchArguments, profileGuidance, readCatalog, readSkill, skillSelectionText } from "../lib/runtime.js";

const root = fileURLToPath(new URL("..", import.meta.url));
const json = async (path) => JSON.parse(await readFile(join(root, path), "utf8"));
const QE_COMMIT = "70df27cbd6a5ad6808499e934d2c72be4f8bef1e";
const QE = {
  "is-is-not-scoping": { sourcePath: "skills/problem-solving/is-is-not-scoping", profiles: ["manufacturing", "analysis"] },
  "5why-root-cause": { sourcePath: "skills/problem-solving/5why-root-cause", profiles: ["manufacturing", "analysis"] },
  "fishbone-analysis": { sourcePath: "skills/problem-solving/fishbone-analysis", profiles: ["manufacturing", "analysis"] },
  "8d-report-writing": { sourcePath: "skills/documentation/8d-report-writing", profiles: ["manufacturing"] },
};
/** Pi's frontmatter fields of a generated routing skill (name and the JSON-quoted description line). */
const frontmatter = (text) => {
  const block = /^---\n([\s\S]*?)\n---\n/.exec(text)?.[1] ?? "";
  return { name: /^name: (.+)$/m.exec(block)?.[1], description: JSON.parse(/^description: (.+)$/m.exec(block)?.[1] ?? "null") };
};
const route = async (id) => readFile(join(root, "skills", `wb-${id}`, "SKILL.md"), "utf8");

test("routing descriptions are generated from the catalog, name requests and stay within Pi's limits", async () => {
  const catalog = await readCatalog(root);
  let total = 0;
  for (const profile of [...catalog.profiles, catalog.discovery.devtools]) {
    assert(typeof profile.routing === "string" && profile.routing.trim().length > 40, `${profile.id} routing text`);
    const { name, description } = frontmatter(await route(profile.id));
    assert.equal(name, `wb-${profile.id}`);
    assert.equal(description, `${profile.title}. ${profile.routing}`);
    assert(description.length <= 1024, `wb-${profile.id} description has ${description.length} characters`);
    total += description.length;
  }
  // Includes the three command-only descriptions.
  assert(total < 3_000, `routing descriptions total ${total} characters`);
});

test("only explicitly requested workflows offer a conditional requirements check", async () => {
  const catalog = await readCatalog(root);
  const { description } = frontmatter(await route("requirements"));
  for (const phrase of ["기능 기획", "개선안 구체화", "출시까지 해야 할 일"]) assert(description.includes(phrase));
  assert.match(catalog.requirementsCheck, /완료 조건.*우선순위.*명확한 버그 수정·단순 변경·사실 조회는 건너뛴다/);
  for (const { id } of catalog.profiles) {
    const native = await route(id);
    const pinned = await profileGuidance(root, catalog, id);
    const expected = id !== "requirements";
    const manual = catalog.discovery.manualProfiles.includes(id);
    assert.equal(pinned.includes(catalog.requirementsCheck), expected, id);
    assert.equal(native.includes(catalog.requirementsCheck), manual && expected, id);
    assert.equal(native.includes("(../wb-requirements/SKILL.md)"), manual && expected, id);
    assert.equal(pinned.includes(JSON.stringify(join(root, "skills/wb-requirements/SKILL.md"))), expected, id);
  }
});

test("only explicit workflows prescribe task choices and consultations", async () => {
  const catalog = await readCatalog(root);
  assert.match(catalog.selectionRule, /주 프로필에서만.*한 곳만.*연쇄 참조/);
  for (const profile of catalog.profiles) {
    const native = await route(profile.id);
    const pinned = await profileGuidance(root, catalog, profile.id);
    const choices = [...profile.focus.matchAll(/`([^`]+)`/g)].map((match) => match[1]);
    assert(choices.length > 0, profile.id);
    for (const id of choices) assert(profile.skills.includes(id), `${profile.id}: unknown choice ${id}`);
    const manual = catalog.discovery.manualProfiles.includes(profile.id);
    assert(pinned.includes(catalog.selectionRule) && pinned.includes(profile.focus), profile.id);
    assert.equal(native.includes(catalog.selectionRule), manual, profile.id);
    assert.equal(native.includes(profile.focus), manual, profile.id);
    assert(Buffer.byteLength(pinned) < 12_000, profile.id);
    for (const [target, condition] of Object.entries(profile.consult ?? {})) {
      assert.notEqual(target, profile.id);
      assert.notEqual(target, "requirements", "requirements has its own conditional check");
      const other = catalog.profiles.find((entry) => entry.id === target);
      assert(other && condition.trim(), `${profile.id}: ${target}`);
      assert.equal(native.includes(`${condition} → [wb-${target}](../wb-${target}/SKILL.md)`), manual);
      assert(pinned.includes(`${condition} → ${JSON.stringify(join(root, `skills/wb-${target}/SKILL.md`))}`));
      for (const text of [native, pinned]) assert(!text.includes(other.focus), `do not inline ${target}`);
    }
  }
});

test("automatic indexes retain specialist access without indirect workflow or generic method imports", async () => {
  const manifest = await json("package.json");
  assert.deepEqual(manifest.pi.skills, ["./skills"]);
  const catalog = await readCatalog(root);
  const directories = (await readdir(join(root, "skills"), { withFileTypes: true })).filter((entry) => entry.isDirectory()).map((entry) => entry.name).sort();
  const manual = ["wb-analysis", "wb-coding", "wb-requirements"];
  const automatic = ["wb-devtools", "wb-game", "wb-manufacturing", "wb-promo", "wb-research", "wb-video", "wb-vision"];
  assert.deepEqual(directories, [...manual, ...automatic].sort());
  const references = new Set();
  for (const name of directories) {
    const text = await route(name.slice(3));
    assert.equal(/^disable-model-invocation: true$/m.test(text), manual.includes(name), name);
    if (manual.includes(name)) continue;
    assert.doesNotMatch(text, /\.\.\/wb-|WORKFLOWS\.ko|Ponytail|search-first|verification-before-completion|structured-root-cause-research|requirements-elicitation|vendor\/problem-solving\//i);
    for (const skill of catalog.skills) {
      if (text.includes(`](../../${skill.path})`)) {
        references.add(skill.id);
        assert(text.includes(`- **${skill.id}**: ${skill.notes.join(" ")}`), `${name}: retain adapter and permission notes for ${skill.id}`);
      }
    }
  }
  assert.deepEqual(catalog.skills.filter(s => !references.has(s.id)).map(s => s.id).sort(),
    ["ponytail", "ponytail-review", "problem-solving", "requirements-elicitation", "search-first", "structured-root-cause-research", "verification-before-completion"]);
  const devtools = await route("devtools");
  for (const id of ["archify", "modern-web-guidance", "chrome-extensions", "find-docs", "ast-grep", "property-based-testing"]) {
    assert(devtools.includes(`- **${id}**:`), id);
  }
});

test("the four Quality-Engineering child skills are catalog entries for their original SKILL.md at the locked commit", async () => {
  const catalog = await readCatalog(root);
  const locks = (await json("sources.lock.json")).sources;
  const source = (await json("sources.json")).sources.find((item) => item.id === "quality-engineering");
  assert.equal(locks["quality-engineering"].commit, QE_COMMIT);
  assert.equal(source.license, "MIT");
  const tracked = new Set((await json("vendor-integrity.json")).files.map((file) => file.path));
  const notices = await readFile(join(root, "THIRD_PARTY_NOTICES.md"), "utf8");
  assert(notices.includes(`https://github.com/RBraga01/Quality-Engineering-Skills/tree/${QE_COMMIT}`), "notice row");
  assert(tracked.has("vendor/quality-engineering/LICENSE"));
  for (const [id, expected] of Object.entries(QE)) {
    const skill = catalog.skills.find((item) => item.id === id);
    assert(skill, id);
    assert(source.include.includes(expected.sourcePath), `${id} is a bundled path of the source`);
    assert.equal(skill.sourceId, "quality-engineering");
    assert.equal(skill.sourcePath, expected.sourcePath);
    assert.equal(skill.path, `vendor/quality-engineering/${expected.sourcePath}/SKILL.md`);
    assert(tracked.has(skill.path), `${id} SKILL.md is an integrity-tracked vendor file`);
    assert.equal(/^name: (\S+)$/m.exec(await readFile(join(root, skill.path), "utf8"))?.[1], id, "the catalog id is the upstream skill name");
    assert.deepEqual(skill.source, {
      repository: "RBraga01/Quality-Engineering-Skills", path: `${expected.sourcePath}/SKILL.md`, commit: QE_COMMIT, license: "MIT",
      url: `https://github.com/RBraga01/Quality-Engineering-Skills/blob/${QE_COMMIT}/${expected.sourcePath}/SKILL.md`,
    });
    assert.deepEqual(skill.profiles, expected.profiles);
    assert(skill.notes.length > 0 && skill.dependencies.length === 0, id);
    for (const profile of catalog.profiles) {
      const text = await route(profile.id);
      const listed = expected.profiles.includes(profile.id);
      assert.equal(profile.skills.includes(id), listed, `${profile.id} membership of ${id}`);
      assert.equal(text.includes(`](../../${skill.path})`), listed, `wb-${profile.id} table link for ${id}`);
      if (listed) assert(text.includes(`- **${id}**: ${skill.notes.join(" ")}`), `wb-${profile.id} notes for ${id}`);
    }
  }
});

test("the new entries keep the Pi guidance on evidence, candidates and customer actions", async () => {
  const catalog = await readCatalog(root);
  const notes = (id) => catalog.skills.find((skill) => skill.id === id).notes.join(" ");
  assert.match(notes("5why-root-cause"), /다섯 단계나 단일 원인을 강제하지 않는다/);
  assert.match(notes("fishbone-analysis"), /원인 후보다\. 확정 원인으로 보고하지 않/);
  assert.match(notes("is-is-not-scoping"), /사실로 채우지 않/);
  assert.match(notes("8d-report-writing"), /완료형으로 쓰지 않/);
  assert.match(notes("8d-report-writing"), /제출·서명·통지는 사용자가 직접/);
  assert.match(catalog.profiles.find((profile) => profile.id === "manufacturing").guidance, /8D Report Writing only for a customer-facing report draft/);
});

test("profile guidance, one-shot selection and completion reach the four skills", async () => {
  const catalog = await readCatalog(root);
  for (const profile of ["manufacturing", "analysis"]) {
    const guidance = await profileGuidance(root, catalog, profile);
    for (const [id, expected] of Object.entries(QE)) {
      const path = JSON.stringify(join(root, catalog.skills.find((skill) => skill.id === id).path));
      assert.equal(guidance.includes(path), expected.profiles.includes(profile), `${profile} guidance and ${id}`);
    }
    assert(Buffer.byteLength(guidance) < 12_000, `${profile} guidance is ${Buffer.byteLength(guidance)} bytes`);
  }
  for (const id of Object.keys(QE)) {
    const skill = catalog.skills.find((item) => item.id === id);
    const selection = await readSkill(root, skill);
    assert.equal(selection.baseDir, join(root, skill.path.slice(0, -"/SKILL.md".length)));
    const text = skillSelectionText([selection], root);
    assert(text.includes(`Base directory: ${JSON.stringify(selection.baseDir)}`));
    assert(text.includes(selection.raw));
    for (const note of skill.notes) assert(text.includes(`- ${note}`), `${id} note`);
  }
  const values = (prefix) => completeWorkbenchArguments(prefix, catalog).map((item) => item.value);
  assert.deepEqual(values("skill 5w"), ["skill 5why-root-cause"]);
  assert.deepEqual(values("skill is-"), ["skill is-is-not-scoping"]);
  assert.deepEqual(values("skill fish"), ["skill fishbone-analysis"]);
  assert.deepEqual(values("skill 8d"), ["skill 8d-problem-solving", "skill 8d-report-writing"]);
});

test("the research index is named by a resolvable link and package path, not a routing-skill-relative path", async () => {
  const catalog = await readCatalog(root);
  const research = catalog.profiles.find((profile) => profile.id === "research");
  const indexPath = "vendor/research-agent-skills/skills/research-agent-skills/references/catalog.md";
  assert.deepEqual(research.indexes.map((index) => index.path), [indexPath]);
  await readFile(join(root, indexPath), "utf8");
  // The measured miss: a bare `references/catalog.md` resolved against skills/wb-research/.
  assert.doesNotMatch(research.guidance, /\(references\/catalog\.md\)/);
  const text = await route("research");
  assert(text.includes(`## Indexes\n\n- [Research Agent Skills index](../../${indexPath}) (package path \`${indexPath}\`)`), "generated link and package path");
  const note = catalog.skills.find((skill) => skill.id === "research-agent-skills").notes[0];
  assert(note.includes(`패키지 경로 ${indexPath}`), "the index skill's note names the package path");
  const guidance = await profileGuidance(root, catalog, "research");
  assert(guidance.includes(`- Research Agent Skills index: ${JSON.stringify(join(root, indexPath))}`), "/workbench use research names the absolute index path");
  const workflows = await readFile(join(root, "docs/WORKFLOWS.ko.md"), "utf8");
  assert(workflows.includes(`](../${indexPath})`), "WORKFLOWS links the index");
  for (const profile of catalog.profiles.filter((item) => item.id !== "research")) {
    assert(!profile.indexes?.some((index) => index.path === indexPath), profile.id);
  }
});

test("only video advertises generic generation; promo retains campaign-specific access", async () => {
  const catalog = await readCatalog(root);
  const native = await route("promo");
  const promo = frontmatter(native).description;
  const video = frontmatter(await route("video")).description;
  for (const cue of ["Runway", "text-to-video", "image-to-video", "컷 편집", "납품 검수"]) {
    assert(video.includes(cue) && !promo.includes(cue), cue);
  }
  for (const cue of ["핵심 메시지", "게임 트레일러", "스토어 캡슐", "광고 소재"]) {
    assert(promo.includes(cue) && !video.includes(cue), cue);
  }
  for (const text of [native, await profileGuidance(root, catalog, "promo")]) {
    assert.match(text, /Runway MCP.*docs\/RUNWAY\.md.*기존 영상 편집.*Video Director/);
  }
  const guide = await readFile(join(root, "docs/RUNWAY.md"), "utf8");
  assert(guide.includes("pi mcp add runway --url https://mcp.runwayml.com/mcp --exposure deferred"));
  assert.match(guide, /pi mcp login runway/);
  assert.match(guide, /프롬프트·견적만 요청받았다면 생성하지 않는다/);
});

test("video exposes authoring, render and QC skills without registering helper guides as commands", async () => {
  const catalog = await readCatalog(root);
  const video = catalog.profiles.find(p => p.id === "video");
  const pinned = await profileGuidance(root, catalog, "video");
  const native = await route("video");
  for (const text of [pinned, native]) {
    assert.match(text, /docs\/RUNWAY\.md.*편집·검수·프롬프트 작성만 요청받으면 생성하지 않는다/);
    assert.match(text, /docs\/video\/HYPERFRAMES\.md.*자동 설치·업그레이드·피드백 전송/);
  }
  for (const id of ["storyboard", "cinematography", "visual-continuity", "runway-video", "short-form", "video-qa", "remotion"]) {
    const skill = catalog.skills.find(s => s.id === id);
    assert.deepEqual(skill.profiles, ["video"]);
    assert.equal(skill.sourceId, "pi-workbench");
    const selection = await readSkill(root, skill);
    assert.equal(frontmatter(selection.raw).name, id);
    assert(pinned.includes(JSON.stringify(selection.path)));
    assert(skillSelectionText([selection], root).includes(selection.raw));
  }
  const hfFiles = (await json("vendor-integrity.json")).files.filter(f => f.path.startsWith("vendor/hyperframes/"));
  assert(hfFiles.every(f => f.path.endsWith(".md") || f.path === "vendor/hyperframes/LICENSE"));
  const guide = await readFile(join(root, "docs/video/HYPERFRAMES.md"), "utf8");
  for (const id of ["hyperframes", "media-use", "general-video", "hyperframes-core", "hyperframes-keyframes", "hyperframes-animation", "hyperframes-audio", "hyperframes-cli", "hyperframes-registry"]) {
    const path = `vendor/hyperframes/skills/${id}/SKILL.md`;
    assert(hfFiles.some(f => f.path === path), `preserve the locked ${id} original`);
    assert(!guide.includes(`](../../${path})`), `do not route through upstream ${id} instructions`);
    assert.equal(video.skills.includes(id), ["hyperframes", "media-use"].includes(id));
  }
});

test("native, pinned and one-shot video editing paths use Pi guides, not upstream setup instructions", async () => {
  const catalog = await readCatalog(root);
  for (const id of ["hyperframes", "media-use", "video-director"]) {
    const skill = catalog.skills.find(s => s.id === id);
    const path = `docs/video/${id}/SKILL.md`;
    assert.equal(skill.path, path);
    assert.equal(skill.sourceId, "pi-workbench");
    for (const profile of skill.profiles) {
      assert((await route(profile)).includes(`](../../${path})`));
      assert((await profileGuidance(root, catalog, profile)).includes(JSON.stringify(join(root, path))));
    }
    const selection = await readSkill(root, skill);
    assert.equal(frontmatter(selection.raw).name, id);
    for (const placement of ["embedded", "after"]) {
      const text = skillSelectionText([selection], root, placement);
      assert.match(text, /HYPERFRAMES_NO_TELEMETRY=1/);
      assert.match(text, /설치.*업데이트.*피드백 전송/);
      assert.doesNotMatch(text, /npx hyperframes|install and sign in|\/vendor\/.*\/SKILL\.md/);
    }
  }
});

test("Remotion references are portable and provider requests stay with the main session", async () => {
  const catalog = await readCatalog(root);
  const select = async id => readSkill(root, catalog.skills.find(s => s.id === id));
  const { raw } = await select("remotion");
  assert.doesNotMatch(raw, /~\/|\/home\/|\.pi\/agent|[a-f0-9]{40}/);
  assert.match(raw, /remotion-best-practices[\s\S]*PI_WORKBENCH_REMOTION_SKILL[\s\S]*https:\/\/www\.remotion\.dev\/docs\//);
  for (const id of ["runway-video", "sound-effects", "music"]) {
    const text = skillSelectionText([await select(id)], root).split("--- BEGIN BUNDLED SKILL.md ---")[0];
    assert.match(text, /Orche 워커는 MCP 호출 대신 .*메인에 반환/);
  }
  for (const guide of ["RUNWAY", "ELEVENLABS"]) {
    const text = await readFile(join(root, `docs/${guide}.md`), "utf8");
    assert.match(text, /Orche 워커는 메인의 MCP나 `tool_search`를 상속하지 않는다/);
    assert.match(text, /서버를 등록하거나 로그인·직접 API 호출을 하지 않는다/);
  }
});

test("ElevenLabs routes use hosted MCP and distinguish speech from SFX and music", async () => {
  const catalog = await readCatalog(root);
  for (const id of ["game", "promo", "video"]) {
    for (const text of [await route(id), await profileGuidance(root, catalog, id)]) {
      assert.match(text, /docs\/ELEVENLABS\.md/);
      assert.match(text, /eleven_v4.*v3로 자동 대체하지 않는다/);
    }
  }
  for (const id of ["sound-effects", "music"]) {
    const selection = await readSkill(root, catalog.skills.find((skill) => skill.id === id));
    const [instructions] = skillSelectionText([selection], root).split("--- BEGIN BUNDLED SKILL.md ---");
    assert.match(instructions, /tool_search.*elevenlabs MCP.*Flow/);
    assert.match(instructions, /ElevenLabs MCP·OAuth/);
    assert.doesNotMatch(instructions, /ELEVENLABS_API_KEY|eleven_v4/);
  }
});

test("representative requests map onto routing wording and catalog membership (structural, not model selection)", async () => {
  const catalog = await readCatalog(root);
  const { requests, scenarios } = await json("tests/routing-requests.json");
  assert.equal(new Set(requests.map((item) => item.id)).size, requests.length, "unique request ids");
  assert(scenarios.readonly && scenarios.readonly.tools === "read,grep,find,ls", "the default scenario stays the read-only routing measurement");
  for (const { id } of catalog.profiles) {
    const solo = requests.filter((r) => r.profiles.length === 1 && r.profiles[0] === id && r.skills.length);
    assert(solo.length >= 2, `${id} needs two standalone positive requests`);
    assert(requests.some((r) => r.profiles[0] === id && r.avoidProfiles?.length), `${id} needs a boundary case`);
  }
  const count = (test) => requests.filter(test).length;
  assert(count((item) => item.specialist && item.round === 2) >= 4, "specialists whose names the request does not suggest");
  assert(count((item) => item.skills.includes("statistical-power")) >= 5, "sample-size requests, Korean and English, explicit and indirect");
  assert(count((item) => item.avoidSkills?.includes("archify")) >= 2, "diagram requests where Archify should stay closed");
  const index = await readFile(join(root, "vendor/research-agent-skills/skills/research-agent-skills/references/catalog.md"), "utf8");
  for (const item of requests) {
    for (const id of item.profiles) {
      const profile = catalog.profiles.find((entry) => entry.id === id);
      assert(profile, `${item.id}: profile ${id}`);
      if (item.skills.length) assert(item.skills.some((skill) => profile.skills.includes(skill)),
        `${item.id}: ${id} cannot directly reach any expected skill`);
    }
    for (const id of item.avoidProfiles ?? []) {
      assert(catalog.profiles.some((profile) => profile.id === id) && !item.profiles.includes(id), `${item.id}: invalid exclusion ${id}`);
    }
    const { description } = frontmatter(await route(item.profiles[0]));
    for (const cue of item.cues) assert(description.includes(cue), `${item.id}: wb-${item.profiles[0]} description names "${cue}"`);
    for (const id of item.skills) {
      const skill = catalog.skills.find((entry) => entry.id === id);
      assert(skill, `${item.id}: skill ${id}`);
      assert(skill.profiles.some((profile) => item.profiles.includes(profile)), `${item.id}: ${id} is reachable from an acceptable profile`);
    }
    if (item.specialist) {
      assert.match(index, new RegExp(`\`${item.specialist}\``), `${item.id}: the research index lists ${item.specialist}`);
      await readFile(join(root, "vendor/research-agent-skills/skills", item.specialist, "SKILL.md"), "utf8");
    }
    if (item.scenario) assert(scenarios[item.scenario], `${item.id}: scenario ${item.scenario}`);
    // A negative request accepts no skill and names the skills that should stay closed.
    if (!item.skills.length) {
      assert(item.avoidSkills?.length, `${item.id}: a negative request lists avoidSkills`);
      for (const id of item.avoidSkills) assert(catalog.skills.some((entry) => entry.id === id), `${item.id}: avoided skill ${id}`);
    }
    if (item.round === 2) assert(item.heldOut && item.cues.length === 0, `${item.id}: round-2 requests are held out and carry no cues`);
  }
});

test("visual verification and capture notes point to pi-gui and gui: true (wb-coding, wb-game)", async () => {
  const coding = await readFile(join(root, "skills/wb-coding/SKILL.md"), "utf8");
  const game = await readFile(join(root, "skills/wb-game/SKILL.md"), "utf8");
  const note = (text, id) => text.split("\n").find((line) => line.startsWith(`- **${id}**:`)) ?? "";
  assert.match(note(coding, "frontend-design"), /시각 검수는 browser_\* 또는 pi-gui 비공개 데스크톱\(`\/skill:pi-gui`\).*`gui: true`/);
  for (const id of ["create-game-assets", "game-feel"]) assert.match(note(game, id), /pi-gui 비공개 데스크톱\(`\/skill:pi-gui`\).*orche_task에 `gui: true`/, id);
  // The routing skills name the pi-gui skill, not a sibling checkout path.
  assert.doesNotMatch(coding + game, /\.\.\/pi-gui|pi-gui\/skills/);
});
