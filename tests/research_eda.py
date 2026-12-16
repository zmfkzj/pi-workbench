"""Offline bounded EDA regressions: python3 -B tests/research_eda.py."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


SCRIPTS = (Path(__file__).resolve().parents[1] / "vendor/research-agent-skills/skills"
           / "exploratory-data-analysis/scripts")
# Several research skills have unrelated scripts named _common.py.
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]), patch.dict(sys.modules):
    sys.modules.pop("_common", None)
    import _tabular as eda


class BoundedTracking(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "rows.csv"
        self.enterContext(patch.object(eda, "MAX_TRACKED_LEAKAGE_KEYS", 2))

    def reports(self, *rows, **options):
        self.path.write_text("subject,site,split\n" + "\n".join(rows), encoding="utf-8")
        profile = eda.profile_table(self.path, **options)
        audit = eda.audit_missingness_and_leakage(
            self.path, entity_column="subject", group_column="site", split_column="split", **options
        )
        self.assertNotRegex(json.dumps([profile, audit]), r"private-|secret-")
        return profile, audit

    def test_tracked_repeats_after_overflow_are_still_counted(self):
        for reveal in (False, True):
            with self.subTest(reveal=reveal):
                profile, audit = self.reports(
                    "private-a,secret-x,train", "private-b,secret-y,train",
                    "private-c,secret-z,train", "private-a,secret-x,test",
                    "private-a,secret-x,train", reveal_identifiers=reveal,
                )
                self.assertEqual(profile["duplicate_row_count_in_scanned_rows"], 1)
                self.assertTrue(profile["duplicate_tracking_truncated"])
                self.assertFalse(audit["row_limit_reached"])
                leakage = audit["leakage_audit"]
                self.assertTrue(leakage["tracking_truncated"])
                self.assertEqual(leakage["status"], "potential_leakage_detected")
                self.assertEqual(leakage["entity_tokens_in_multiple_splits"], 1)
                self.assertEqual(leakage["group_tokens_in_multiple_splits"], 1)
                self.assertEqual(leakage["identical_row_hashes_in_multiple_splits"], 1)

    def test_full_without_overflow_is_not_truncated(self):
        profile, audit = self.reports("a,x,train", "b,y,test", "a,x,train", "a,x,train")
        self.assertEqual(profile["duplicate_row_count_in_scanned_rows"], 2)
        self.assertFalse(profile["duplicate_tracking_truncated"])
        leakage = audit["leakage_audit"]
        self.assertFalse(leakage["tracking_truncated"])
        self.assertEqual(leakage["status"], "not_detected_in_scanned_rows")

    def test_entity_and_group_matches_do_not_require_a_row_match(self):
        for row, entities, groups in (("a,z,test", 1, 0), ("c,y,test", 0, 1)):
            with self.subTest(row=row):
                _, audit = self.reports("a,x,train", "b,y,train", row)
                leakage = audit["leakage_audit"]
                self.assertTrue(leakage["tracking_truncated"])
                self.assertEqual(leakage["entity_tokens_in_multiple_splits"], entities)
                self.assertEqual(leakage["group_tokens_in_multiple_splits"], groups)
                self.assertEqual(leakage["identical_row_hashes_in_multiple_splits"], 0)

    def test_overflow_keys_are_not_retained_or_reported_as_clean(self):
        profile, audit = self.reports("a,x,train", "b,y,train", "c,z,train", "c,z,test", "c,z,train")
        self.assertEqual(profile["duplicate_row_count_in_scanned_rows"], 0)
        self.assertTrue(profile["duplicate_tracking_truncated"])
        self.assertIn("lower bound", " ".join(profile["limitations"]))
        leakage = audit["leakage_audit"]
        self.assertTrue(leakage["tracking_truncated"])
        self.assertEqual(leakage["status"], "inconclusive_truncated_scan")
        self.assertEqual(leakage["entity_tokens_in_multiple_splits"], 0)
        self.assertEqual(leakage["group_tokens_in_multiple_splits"], 0)
        self.assertEqual(leakage["identical_row_hashes_in_multiple_splits"], 0)

    def test_row_limit_is_separate_from_key_limit(self):
        profile, audit = self.reports("a,x,train", "b,y,test", "a,x,test", max_rows=2)
        for report in (profile, audit):
            self.assertEqual(report["rows_scanned"], 2)
            self.assertTrue(report["row_limit_reached"])
        self.assertFalse(profile["duplicate_tracking_truncated"])
        self.assertFalse(audit["leakage_audit"]["tracking_truncated"])
        self.assertEqual(audit["leakage_audit"]["status"], "inconclusive_truncated_scan")
        no_split = eda.audit_missingness_and_leakage(self.path, max_rows=2)
        self.assertEqual(no_split["leakage_audit"]["status"], "not_assessed_without_split_column")

    def test_partition_limit_still_rejects_new_groups(self):
        with (patch.object(eda, "MAX_DISTINCT_GROUPS", 2),
              self.assertRaisesRegex(eda.CliError, "too many distinct")):
            self.reports("a,x,train", "b,y,train", "c,z,train")


if __name__ == "__main__":
    unittest.main()
