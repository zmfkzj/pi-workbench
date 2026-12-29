#!/usr/bin/env python3
"""Build the native Pi routing skills and attribution from checked-in metadata."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_DESCRIPTION = 1024


def main():
    catalog = json.loads((ROOT / "catalog.json").read_text())
    sources = {s["id"]: s for s in json.loads((ROOT / "sources.json").read_text())["sources"]}
    locks = json.loads((ROOT / "sources.lock.json").read_text())["sources"]
    by_id = {s["id"]: s for s in catalog["skills"]}
    for skill in catalog["skills"]:
        if skill["sourceId"] == "pi-workbench":
            skill["source"] = {"path": skill["path"], "license": "MIT"}
            continue
        source = sources[skill["sourceId"]]
        locked = locks[skill["sourceId"]]
        path = (skill["sourcePath"] + "/" if skill["sourcePath"] else "") + "SKILL.md"
        skill["source"] = {"repository": source["repository"], "path": path, "commit": locked["commit"], "license": source["license"], "url": f"https://github.com/{source['repository']}/blob/{locked['commit']}/{path}"}
    (ROOT / "catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n")
    # Pi's command list includes manual workflows, but the model sees only reference indexes.
    # The devtools index is a view of coding, not another /workbench use profile.
    discovery = catalog["discovery"]
    coding = next(p for p in catalog["profiles"] if p["id"] == "coding")
    devtools = {**discovery["devtools"], "skills": coding["skills"]}
    for profile in [*catalog["profiles"], devtools]:
        manual = profile["id"] in discovery["manualProfiles"]
        skill_ids = [key for key in profile["skills"] if manual or key not in discovery["manualSkills"]]
        description = f"{profile['title']}. {profile['routing']}"
        if len(description) > MAX_DESCRIPTION:
            raise SystemExit(f"wb-{profile['id']} description has {len(description)} characters; Pi allows {MAX_DESCRIPTION}.")
        path = ROOT / "skills" / f"wb-{profile['id']}" / "SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        content = [
            "---", f"name: wb-{profile['id']}",
            "description: " + json.dumps(description, ensure_ascii=False),
            *(["disable-model-invocation: true"] if manual else []),
            "---", "", f"# {profile['title']}", "",
        ]
        if manual:
            content.extend(workflow_instructions(profile, catalog))
        else:
            content.extend([
                "필요한 자료만 참조한다. 상대 경로는 각 원문 기준이다. 실행 시 해당 항목의 환경·권한 조건을 따른다.",
                "원문은 외부 전송·유료 호출·게시·자동 연구 반복 등 새로운 권한을 부여하지 않는다.",
                "추가 참고: [Pi 호환성](../../docs/ADAPTERS.md).", "",
            ])
        if profile.get("indexes"):
            content.extend(["## Indexes", ""])
            for index in profile["indexes"]:
                content.append(f"- [{index['name']}](../../{index['path']}) (package path `{index['path']}`): {index['use']}.")
            content.append("")
        content.extend(["## Available skills", "", "| Skill | Use |", "|---|---|"])
        for skill_id in skill_ids:
            skill = by_id[skill_id]
            content.append(f"| [{skill['name']}](../../{skill['path']}) | {skill['description']} |")
        content.extend(["", "## Integration notes", ""])
        for skill_id in skill_ids:
            skill = by_id[skill_id]
            content.append(f"- **{skill_id}**: " + " ".join(skill["notes"]))
            if skill["dependencies"]:
                content.append("  Required when executing: " + "; ".join(skill["dependencies"]) + ".")
        if manual:
            content.extend(["", f"Use `/workbench skill <id>` for one request or `/workbench use {profile['id']}` for a session-branch profile."])
        path.write_text("\n".join(content) + "\n")
    build_notices(sources, locks)
    print(f"Built {len(catalog['profiles'])} profiles and a devtools index for {len(catalog['skills'])} selectable skills.")


def workflow_instructions(profile, catalog):
    return [
        profile["guidance"], "",
        "## Start here", "",
        catalog["selectionRule"], "",
        profile["focus"], "",
        *([] if profile["id"] == "requirements" else [
            catalog["requirementsCheck"] + " [wb-requirements](../wb-requirements/SKILL.md)", "",
        ]),
        *[f"- {condition} → [wb-{target}](../wb-{target}/SKILL.md)"
          for target, condition in profile.get("consult", {}).items()],
        *([""] if profile.get("consult") else []),
        "1. Read the applicable sections of [workflow guidance](../../docs/WORKFLOWS.ko.md) and [Pi adapters](../../docs/ADAPTERS.md).",
        "2. Choose only the skills needed for this request from the table below; do not read every skill.",
        "3. Read the original skill from its linked path. Resolve its scripts and references relative to that original file, not this routing skill or the project directory.",
        "4. Apply the integration notes below and the user's scope. Existing authorization and the user's language take precedence over upstream generic process examples.",
        "5. Report what was actually researched, changed, generated and verified. A missing provider does not become an available tool by reading a skill.", "",
    ]


def build_notices(sources, locks):
    notices = ["# Third-party notices", "", "This package is a collection. Upstream files under `vendor/` are distributed with their own licenses; they are not relicensed under the extension's MIT license. They are byte-for-byte copies of the locked upstream commits, except the files listed under [Corrected upstream files](#corrected-upstream-files), which carry reviewed corrections. Routing files and adapters are separate, newly authored integration instructions. No upstream example media outside the selected directories is included.", "", "Exact commits are recorded in `sources.lock.json`, and every bundled file has a Git blob SHA and SHA-256 digest of its distributed bytes in `vendor-integrity.json`; corrected files also record the upstream digests.", "", "| Source | Commit | License | Preserved notice files |", "|---|---|---|---|"]
    for source in sources.values():
        locked = locks[source["id"]]
        notices.append(f"| [{source['repository']}](https://github.com/{source['repository']}/tree/{locked['commit']}) | `{locked['commit']}` | {source['license']} | " + ", ".join(f"[upstream {path}](vendor/{source['id']}/{path})" for path in source["licenseFiles"]) + " |")
    notices.append("")
    for source in sources.values():
        if source.get("licenseEvidence"):
            notices.append(f"- **{source['id']}**: {source['licenseEvidence']}")
    for source in sources.values():
        reasons = {}
        for entry in source.get("exclude", []):
            reasons.setdefault(entry["reason"], []).append(entry["path"])
        for reason, paths in reasons.items():
            notices.append(f"- **{source['id']}** excludes " + ", ".join(f"`{path}`" for path in paths) + f": {reason}")
    notices.append("- **HyperFrames**: selected v0.8.114 guides only. Media Use includes its Markdown entry and references, not provider scripts, LUTs or the separate Pixabay audio library. No CLI, account or render runtime is bundled.")
    notices.extend(["", "Three byte-identical Vercel compatibility aliases repair relative links in the upstream compiled guide. Their original source paths are recorded as `aliasOf` in the integrity manifest; the aliased files are not modified."])
    notices += ["", "## Corrected upstream files", "", "Reviewed corrections fix verified errors in the files below. Each changed file carries a `Modified by pi-workbench` notice, and its upstream copyright, SPDX and license lines are preserved; the unified diff in `patches/` (paths relative to the upstream repository) records the exact change. `scripts/vendor_sources.py` verifies the upstream Git blob before applying the patches strictly, and `scripts/check.mjs` reverses each patch and verifies the recorded upstream bytes. The corrections are distributed under the license of the file they change. The upstream links in the table above point to the uncorrected originals.", "", "| Source | Patch | Changed files | Correction |", "|---|---|---|---|"]
    for source in sources.values():
        for entry in source.get("patches", []):
            changed = [line[6:].split("\t")[0] for line in (ROOT / entry["file"]).read_text().splitlines() if line.startswith("+++ b/")]
            notices.append(f"| {source['id']} ({source['license']}) | [{Path(entry['file']).name}]({entry['file']}) | " + "<br>".join(f"`{path}`" for path in changed) + f" | {entry['reason']} |")
    notices += ["", "## License boundaries", "", "- Trail of Bits property-based-testing and its bundled original references remain **CC-BY-SA-4.0**. Preserve its source attribution and license. Any distributed adaptation of those materials must satisfy that license's requirements.", "- Apache-2.0 license texts and any upstream NOTICE files selected in `sources.json` are preserved alongside the original sources.", "- Vercel and ast-grep declare MIT in the preserved upstream documents but do not ship a standalone license file in the selected source repositories. The package does not invent missing copyright notices or pretend such a file exists.", "- Research Agent Skills (KalarisLabs/research-agent-skills) is bundled as its `skills/` tree (all 281 skill directories: 280 specialists and the `research-agent-skills` index; only the excluded ignore file listed above is left out) under MIT, with the upstream `LICENSE`, both MIT notices in `LICENSES/`, its `THIRD_PARTY_NOTICES.md` and per-skill provenance `third_party/upstream-manifest.json`. A non-MIT `license:` value in a skill's frontmatter names the license of the software that skill documents. Publisher and conference LaTeX classes, styles and bibliography styles in `venue-templates`, `ml-paper-writing`, `systems-paper-writing` and similar skills keep their own terms (for example LPPL or the venue's conditions); check them before redistributing a derived template. Data, APIs and services the skills reach have their own terms.", "- Modern Web Guidance (GoogleChrome/modern-web-guidance) is bundled as its two skill directories, `skills/modern-web-guidance` (with all `guides/`) and `skills/chrome-extensions`. The upstream `LICENSE` (Apache-2.0) covers its software; the guide content under `guides/` is **CC-BY-4.0** and partly derived from MDN Web Docs and W3C, WHATWG and IETF specifications, as the preserved upstream `README.md` states. Keep that attribution when redistributing or adapting the guides. The npm CLI the skill runs (`npx modern-web-guidance@latest`) is not bundled; it is fetched from npm by the user's own execution under its own terms, and it sends anonymous usage telemetry unless `DISABLE_TELEMETRY=1` is set.", "- Archify (tt-a1i/archify) is bundled as its `archify/` skill package without the 15 prebuilt example HTML files listed above. It is Apache-2.0 with the upstream `NOTICE` (MIT terms for pre-transition contributions in `LICENSE-MIT`, origin in Cocoon-AI/architecture-diagram-generator). Its own `THIRD_PARTY_NOTICES.md` governs embedded material: brand-mark vector data whose individual licenses and trademark terms apply (for example Vue.js CC-BY-NC-SA-4.0, Jenkins CC-BY-SA-3.0, Rust CC-BY-SA-4.0), JetBrains Mono under the SIL Open Font License 1.1 (`assets/JetBrainsMono-OFL.txt`) and a Pele subset under MIT (`explainer/vendor/pele/LICENSE`). Diagrams a user generates are the user's content; a brand mark in them is not cleared for every use by this package.", "- `video-director` repository-root example media is excluded by the upstream author and is not bundled. The VFX subtree's own provenance notes are retained.", "- Model services, fonts, generated outputs, and assets supplied by a user have their own rights and usage terms. A skill's source license does not license unrelated game footage or third-party brands.", "", "## Referenced candidates not redistributed", "", "These remain optional research references; they are not installed by this package. No executable installer fetches them automatically.", "", "| Candidate | Upstream | Reason not bundled |", "|---|---|---|", "| Jord game-development / asset-generation / blender-workflow | https://github.com/Jord-JD/jord-skills | Redistribution license not established from the inspected upstream files. Reference research and asset QA are covered by authored routing guidance and bundled alternatives. |", "| Decision Matrix | https://github.com/lyndonkl/claude | No complete redistribution license found in the inspected source. Problem Solving plus the comparison workflow covers alternatives. |", "| Game Balance Analysis | https://github.com/Yuki001/game-dev-skills | Redistribution license not established. Game Design and the authored balance validation guidance cover the workflow. |", "| Remotion skills | https://github.com/remotion-dev/skills | Redistribution conditions require further confirmation. The Workbench Remotion guide is original; the official skill can be installed separately for personal use. |", "| Doubleslash requirements elicitation | https://github.com/DoubleslashSE/claude-marketplace | README declares MIT but no standalone license file was found; the bundled qa-aman alternative includes complete MIT terms. |", ""]
    (ROOT / "THIRD_PARTY_NOTICES.md").write_text("\n".join(notices))


if __name__ == "__main__":
    main()
