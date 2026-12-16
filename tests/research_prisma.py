"""Offline CLI regressions for PRISMA deduplication and flow counts."""

import csv
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unicodedata
import unittest


SCRIPTS = (Path(__file__).resolve().parents[1] / "vendor/research-agent-skills/skills"
           / "systematic-review-prisma/scripts")


class PrismaTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def cli(self, script, *args):
        return subprocess.run([sys.executable, "-B", SCRIPTS / script, *args], cwd=self.root,
                              capture_output=True, encoding="utf-8")

    def export(self, name, rows):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(["title", "authors", "year", "doi", "pmid"])
            writer.writerows(rows)

    def dedup(self, *inputs):
        result = self.cli("dedupe_records.py", *inputs, "-o", "screen.csv", "--summary", "counts.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)
        self.assertEqual(summary, json.loads((self.root / "counts.json").read_text(encoding="utf-8")))
        with (self.root / "screen.csv").open(encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(summary["records_identified"], sum(summary["per_source"].values()))
        self.assertEqual(summary["records_to_screen"], len(rows))
        self.assertEqual(summary["duplicates_removed"], len(summary["removals"]))
        self.assertEqual(summary["records_identified"], len(rows) + summary["duplicates_removed"])
        return rows, summary

    def test_same_basename_and_repeated_path_have_distinct_source_ids(self):
        self.export("a/export.csv", [["Editorial", "Kim", 2022, "10.0000/a"]])
        self.export("b/export.csv", [["Editorial", "Lee", 2022, "10.0000/b"]])
        paths = ("a/export.csv", "b/export.csv", "a/export.csv")
        rows, summary = self.dedup(*paths)
        self.assertEqual(len(rows), 2)
        self.assertEqual(list(summary["source_paths"].values()), list(paths))
        a, b, c = summary["source_paths"]
        self.assertEqual(summary["per_source"], {a: 1, b: 1, c: 1})
        self.assertEqual(rows[0]["sources"], f"{a};{c}")
        self.assertEqual(rows[1]["sources"], b)
        self.assertEqual(summary["removals"], [{"source_id": c, "source_record": 1,
                                               "kept_record_id": rows[0]["record_id"], "reason": "doi"}])

    def test_unicode_and_source_record_trace(self):
        title = "미세먼지와 수면"
        self.export("records.csv", [[title, "김", "2021"], [title, "박", "2021"],
                                    ["해수면 상승", "김", "2021"],
                                    [unicodedata.normalize("NFD", title), "김", "2021"],
                                    ["A + B", "김", "2021"], ["A - B", "김", "2021"]])
        rows, summary = self.dedup("records.csv")
        self.assertEqual(len(rows), 5)
        self.assertEqual((rows[0]["title"], rows[0]["authors"], rows[0]["source_record"]), (title, "김", "1"))
        self.assertEqual(summary["removals"], [{"source_id": rows[0]["source_id"], "source_record": 4,
                                               "kept_record_id": rows[0]["record_id"],
                                               "reason": "title_year_authors"}])

    def test_conflicts_and_weak_metadata_do_not_remove_records(self):
        rows = [["Editorial", "Kim", 2022, "10.0000/a"], ["Editorial", "Kim", 2022, "10.0000/b"],
                ["Other", "Kim, A", 2022, "10.0000/c"], ["Other", "Kim, B", 2022, "10.0000/c"],
                ["A", "Kim", 2022, "10.0000/d"], ["B", "Kim", 2022, "10.0000/d"],
                ["Title", "Kim", 2022, "", "11"], ["Title", "Kim", 2022, "", "12"],
                ["Unknown", "", 2022], ["Unknown", "Lee", 2022], ["Unknown", "", 2022],
                ["Incomplete", "Kim", ""], ["Incomplete", "Kim", ""],
                ["---", "Kim", 2022], ["---", "Kim", 2022],
                ["Bad", "Kim", 2022, "N/A"], ["Bad", "Kim", 2022, "N/A"]]
        self.export("records.csv", rows)
        kept, _ = self.dedup("records.csv")
        self.assertEqual(len(kept), len(rows))

    def test_missing_data_cannot_bridge_conflicts_in_any_order(self):
        for records in ([["T", "Kim", 2021, doi] for doi in ("10.0000/a", "", "10.0000/b")],
                        [["T", author, 2021, "10.0000/c"] for author in ("Kim", "", "Lee")]):
            for order in itertools.permutations(records):
                with self.subTest(order=order):
                    for output in ('screen.csv', 'counts.json'):
                        (self.root / output).unlink(missing_ok=True)
                    self.export("input.csv", order)
                    kept, _ = self.dedup("input.csv")
                    self.assertEqual(len(kept), 3)
                    self.assertTrue(any(row["dedup_review"] for row in kept))

    def test_existing_input_and_screening_files_are_untouched(self):
        self.export('input.csv', [['Study', 'Kim', 2021]])
        before = (self.root / 'input.csv').read_bytes()
        for args in (['-o', 'input.csv'], ['--summary', 'input.csv'], ['-o', 'same', '--summary', 'same']):
            self.assertEqual(self.cli('dedupe_records.py', 'input.csv', *args).returncode, 2)
        self.assertEqual((self.root / 'input.csv').read_bytes(), before)
        self.assertFalse((self.root / 'deduplicated.csv').exists())

    def test_invalid_utf8_is_not_lossily_matched(self):
        (self.root / "bad.csv").write_bytes(b"title,authors,year\nA\xff,Kim,2021\nA\xfe,Kim,2021\n")
        result = self.cli("dedupe_records.py", "bad.csv", "-o", "screen.csv")
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("Traceback", result.stderr)
        self.assertFalse((self.root / "screen.csv").exists())

    def test_cross_format_matches_and_normalized_doi(self):
        (self.root / "a.ris").write_text("TY  - JOUR\nTI  - 한국어\nAU  - 김\nPY  - 2021\nER  -\n", encoding="utf-8")
        (self.root / "b.bib").write_text(
            "@article{k, title={한국어}, author={김}, year={2021}, doi={10.0000/AbC}}", encoding="utf-8")
        self.export("c.csv", [["한국어", "김", 2021, "https://doi.org/10.0000/abc"]])
        rows, summary = self.dedup("a.ris", "b.bib", "c.csv")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["doi"], "10.0000/AbC")
        self.assertEqual([item["reason"] for item in summary["removals"]], ["title_year_authors", "doi"])

    def flow(self, counts, *args):
        data = counts if isinstance(counts, str) else json.dumps(counts)
        (self.root / "counts.json").write_text(data, encoding="utf-8")
        return self.cli("prisma_flow.py", "counts.json", *args)

    def test_explicit_zero_fails_without_emitting_or_overwriting_a_chart(self):
        counts = {"identification": {"databases": {"DB": 5}}, "reports_included": 0}
        result = self.flow(counts)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("reports_included", result.stderr)
        path = self.root / "prior.dot"
        path.write_bytes(b"old")
        result = self.flow(counts, "--format", "dot", "-o", path)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(path.read_bytes(), b"old")

    def test_omitted_reports_are_derived_and_true_zero_is_allowed(self):
        template = self.cli("prisma_flow.py", "--template")
        self.assertEqual(template.returncode, 0, template.stderr)
        self.assertEqual(self.flow(template.stdout).returncode, 0)
        counts = {"identification": {"databases": {"DB": 5}}, "studies_included": 3}
        result = self.flow(counts)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Reports of included studies<br/>(n = 5)", result.stdout)
        counts.update(studies_included=0, reports_included=0, reports_excluded={"wrong population": 5})
        result = self.flow(counts, "--format", "dot", "-o", "chart.dot")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(r"Reports of included studies\n(n = 0)", (self.root / "chart.dot").read_text(encoding="utf-8"))

    def test_study_count_is_not_invented_or_ignored(self):
        counts = {"identification": {"registers": {"R": 1}}}
        result = self.flow(counts)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("not supplied", result.stdout)
        for studies in (0, 2):
            result = self.flow({**counts, "studies_included": studies})
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "")

    def test_each_path_must_reconcile_independently(self):
        counts = {"identification": {"databases": {"DB": 5}, "registers": {"R": 1}, "other_sources": {"O": 3}},
                  "removed_before_screening": {"duplicates": 1}, "records_excluded_screening": 1,
                  "reports_not_retrieved": 1, "reports_excluded": {"wrong study": 1},
                  "other_sources_not_retrieved": 1, "other_sources_excluded": {"wrong study": 1},
                  "studies_included": 2, "reports_included": 3}
        result = self.flow(counts)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Records screened<br/>(n = 5)", result.stdout)
        for changes in ({"reports_excluded": {"X": 4}, "reports_included": 0, "studies_included": 0},
                        {"other_sources_excluded": {"X": 3}, "reports_included": 1, "studies_included": 1},
                        {"studies_included": 4}, {"reports_included": 0, "studies_included": 1,
                                                  "reports_excluded": {"X": 3}, "other_sources_excluded": {"Y": 2}}):
            with self.subTest(changes=changes):
                result = self.flow({**counts, **changes}, "--format", "dot")
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, "")

    def test_malformed_and_negative_inputs_never_create_output(self):
        base = {"identification": {"databases": {"DB": 5}}}
        for data in ("{", [], {}, {"identification": None}, {"identification": {"databases": {"a": -1, "b": 6}}},
                     {"identification": {}}, {"identification": {"databases": {}}},
                     {**base, "records_excluded_screening": -1}, {**base, "reports_included": False},
                     {**base, "studies_included": -1}, {**base, "reports_not_retrieved": 1.0},
                     {**base, "reports_excluded": {"reason": {"nested": 3}}}, {**base, "reports_excluded": 0},
                     {**base, "reports_included": None}, {**base, "reports_exluded": {"X": 5}},
                     '{"identification":{"databases":{"DB":1,"DB":2}}}'):
            with self.subTest(data=data):
                result = self.flow(data, "-o", "chart.mmd")
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertNotIn("Traceback", result.stderr)
                self.assertFalse((self.root / "chart.mmd").exists())


if __name__ == "__main__":
    unittest.main()
