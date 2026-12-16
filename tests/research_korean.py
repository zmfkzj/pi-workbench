"""Offline regressions for RESEARCH_REVIEW.ko.md #11 and #14."""

import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from unittest.mock import patch


SKILLS = Path(__file__).resolve().parents[1] / "vendor/research-agent-skills/skills"
GRAPH = SKILLS / "research-knowledge-graph/scripts/build_graph.py"
LINTER = SKILLS / "unslop-academic-writing/scripts/slop_check.py"


def cli(script, *args, text=None):
    return subprocess.run([sys.executable, "-B", "-X", "utf8", script, *args],
                          input=text, capture_output=True, encoding="utf-8", timeout=15)


class KnowledgeGraphTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.out = self.root / "kg"

    def check_vault(self, graph):
        vault = self.out / "vault"
        paths = {}
        contents = {}
        for note in vault.glob("*/*.md"):
            self.assertLessEqual(len(note.name.encode("utf-8")), 255)
            text = note.read_text(encoding="utf-8")
            nid = json.loads(re.search(r"^id: (.+)$", text, re.M).group(1))
            self.assertNotIn(nid, paths)
            paths[nid] = note.relative_to(vault).with_suffix("").as_posix()
            contents[nid] = text
        labels = {n["id"]: n["label"] for n in graph["nodes"]}
        self.assertEqual(paths.keys(), labels.keys())
        for nid, label in labels.items():
            self.assertIn(f"# {label}\n", contents[nid])
        for e in graph["links"]:
            src, dst = e["source"], e["target"]
            for a, b in ((src, dst), (dst, src)):
                self.assertIn(f"[[{paths[b]}|{labels[b]}]]", contents[a])
        return paths

    def test_bibtex_unicode_edges_and_slug_collisions(self):
        # Same normalized prefixes, including a pair beyond the old truncation limit.
        prefix = "연구" * 60
        rows = [("가-나", "김민수", "한국학회", "신경 과학"),
                ("가_나", "박지현", "대한학회", "신경-과학"),
                (prefix + "1", "A.B", prefix + "가", "!!!"),
                (prefix + "2", "A B", prefix + "나", "???")]
        library = self.root / "papers.bib"
        library.write_text("\n".join(
            f"@article{{{key},title={{논문}},author={{{author}}},journal={{{venue}}},keywords={{{topic}}}}}"
            for key, author, venue, topic in rows), encoding="utf-8")
        result = cli(GRAPH, library, "--out", self.out)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["nodes"], dict(paper=4, author=4, venue=4, topic=4))
        graph = json.loads((self.out / "graph.json").read_text(encoding="utf-8"))
        labels = {n["id"]: n["label"] for n in graph["nodes"]}
        for key, author, venue, topic in rows:
            related = {e["type"]: labels[e["target"]] for e in graph["links"] if e["source"] == "paper:" + key}
            self.assertEqual(related, dict(authored_by=author, published_in=venue, about=topic))
        paths = self.check_vault(graph)
        self.assertEqual(cli(GRAPH, library, "--out", self.out).returncode, 0)
        note = self.out / "vault" / (paths["paper:가-나"] + ".md")
        note.write_text("내 메모", encoding="utf-8")
        self.assertEqual(cli(GRAPH, library, "--out", self.out).returncode, 2)
        self.assertEqual(note.read_text(encoding="utf-8"), "내 메모")

    def test_csl_stable_ids_and_records_without_keys(self):
        library = self.root / "library.json"
        entries = [{"title": "논문", "author": [{"literal": "김민수", "ORCID": f"0000-0000-0000-000{i}"}],
                    "container-title": "학회지", "ISSN": [f"0000-000{i}"]} for i in (1, 2)]
        entries += [dict(entries[0], DOI="https://doi.org/10.0000/ABC"), dict(entries[0], id=0)]
        library.write_text(json.dumps(entries), encoding="utf-8")
        result = cli(GRAPH, library, "--out", self.out)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["nodes"], dict(paper=4, author=2, venue=2))
        graph = json.loads((self.out / "graph.json").read_text(encoding="utf-8"))
        paths = self.check_vault(graph)
        self.assertIn("paper:10.0000/abc", paths)
        self.assertIn("paper:0", paths)

    def test_duplicate_paper_keys_are_not_silently_merged(self):
        library = self.root / "papers.bib"
        library.write_text("@article{x,title={가}}\n@article{x,title={나}}", encoding="utf-8")
        result = cli(GRAPH, library, "--out", self.out)
        self.assertEqual(result.returncode, 2)
        self.assertIn("duplicate paper key", result.stderr)
        self.assertFalse(self.out.exists())

    def test_openalex_ids_disambiguate_identical_labels(self):
        spec = importlib.util.spec_from_file_location("build_graph", GRAPH)
        kg = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(kg)
        papers = [dict(key=i, title="논문", doi=i, year=2020, keywords=[]) for i in ("1", "2")]

        def record(doi, mailto):
            def entity(kind):
                return {"id": f"https://openalex.org/{kind}{doi}", "display_name": "동명"}
            return {"id": f"W{doi}", "authorships": [{"author": entity("A")}],
                    "primary_location": {"source": entity("S")}, "topics": [entity("T")]}

        with patch.object(kg, "openalex", record), patch.object(kg.time, "sleep"):
            graph, nodes = kg.build(papers, True, None, 3)
        self.assertEqual(len(nodes), 8)
        for i in ("1", "2"):
            targets = {e["target"] for e in graph["links"] if e["source"] == "paper:" + i}
            self.assertEqual(targets, {f"author:A{i}", f"venue:S{i}", f"topic:T{i}"})
        kg.write_vault(graph, nodes, self.out)
        self.check_vault(graph)


class EnglishLinterTests(unittest.TestCase):
    def test_korean_no_score_even_with_english_terms(self):
        korean = "첫 문장입니다. 두 번째 문장입니다."
        for text in (korean, "AI 모델의 정확도를 비교했다.", unicodedata.normalize("NFD", korean) + " DNA", "```\ncode\n```"):
            with self.subTest(text=text):
                result = cli(LINTER, "-", "--json", "--max", "1000", text=text)
                self.assertEqual(result.returncode, 2, result.stderr)
                report = json.loads(result.stdout)
                self.assertEqual(report["status"], "unsupported_language")
                self.assertIsNone(report["slop_index"])
                self.assertIsNone(report["band"])
                if text == korean:
                    self.assertEqual(report["rhythm"]["words"], 0)
        result = cli(LINTER, "-", text=korean)
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("clean", result.stdout)
        self.assertIn("original", result.stdout)

    def test_english_scores_and_thresholds(self):
        result = cli(LINTER, "-", "--json", text="We measured soil moisture. `한글`")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual((report["band"], report["slop_index"], report["rhythm"]["words"]), ("clean", 0, 4))
        result = cli(LINTER, "-", "--json", text="We delve into soil moisture.")
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["slop_index"], 600)
        self.assertEqual(report["findings"][0]["match"], "delve")


if __name__ == "__main__":
    unittest.main()
