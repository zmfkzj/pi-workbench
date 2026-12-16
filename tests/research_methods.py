"""Offline paired method comparison checks: python3 -B tests/research_methods.py"""

import json
import subprocess
import sys
import unittest
from pathlib import Path


SCRIPT = (Path(__file__).resolve().parents[1] / 'vendor/research-agent-skills/skills'
          / 'analytical-method-validation/scripts/compare_methods.py')
PAIRS = 'reference,test\n10,10\n20,21\n30,30\n40,39\n50,50\n'


class PairedMethods(unittest.TestCase):
    def compare(self, *args, data=PAIRS, margin='.7', status=0, fmt='json'):
        result = subprocess.run(
            [sys.executable, '-B', str(SCRIPT), '-i', '-', '--format', fmt,
             '--margin', margin, *args], input=data, text=True,
            capture_output=True, timeout=10,
        )
        self.assertEqual(result.returncode, status, result.stderr)
        self.assertNotIn('Traceback', result.stderr)
        if status == 2:
            self.assertEqual(result.stdout, '')
            self.assertIn('error:', result.stderr)
            return result.stderr
        if fmt != 'json':
            return result.stdout
        report, = json.loads(result.stdout, parse_constant=self.fail)
        return report

    def test_invalid_limits_are_input_errors_not_findings(self):
        for option, invalid in [('--margin', ['0', '-1', 'NaN', 'inf']),
                                ('--lambda', ['0', '-1', 'nan', 'Infinity']),
                                ('--alpha', ['0', '.5', '.8', 'NaN', 'inf']),
                                ('--slope-tolerance', ['-.01', 'nan', 'inf'])]:
            for value in invalid:
                with self.subTest(option=option, value=value):
                    error = self.compare(f'{option}={value}', status=2)
                    self.assertIn(option.lstrip('-'), error)

    def test_every_row_must_be_a_finite_pair(self):
        for data in [PAIRS.replace('20,21', '20,NaN'), PAIRS.replace('20,21', '1e999,21'),
                     PAIRS.replace('20,21', '20,'),
                     '[{"reference":1,"test":2},{"test":2},{"reference":3,"test":3}]']:
            with self.subTest(data=data):
                self.assertIn('row 2', self.compare(data=data, status=2))

    def test_undefined_statistics_are_not_equivalence(self):
        for rows in ['1,3\n2,4', '1,2\n2,3\n3,4', '1,3\n1,4\n1,5',
                     '1,1e300\n2,2e300\n3,4e300']:
            with self.subTest(rows=rows):
                self.compare(data='reference,test\n' + rows, status=2)
        self.compare('--relative', data=PAIRS.replace('20,21', '20,-20'), status=2)

    def test_mean_equivalence_is_neither_agreement_nor_a_null_test(self):
        report = self.compare()
        self.assertTrue(report['tost']['equivalent'])
        # Differences 0, 1, 0, -1, 0: SE = sqrt(.1), t(.95, 4) = 2.1318467863.
        lo, hi = report['tost']['ci_1_minus_2alpha']
        self.assertAlmostEqual(hi, .67414914673)
        self.assertAlmostEqual(lo, -hi)
        self.assertAlmostEqual(report['bland_altman']['loa_upper'], 1.3859292911)
        for margin in ('.6', str(hi)):
            narrow = self.compare(margin=margin, status=1)
            self.assertEqual(narrow['paired_t_p_value'], 1)
            self.assertFalse(narrow['tost']['equivalent'])

    def test_relative_uses_pair_mean_for_both_intervals(self):
        report = self.compare('--relative', '--alpha', '.0975', margin='10')
        expected = (100 / 20.5 - 100 / 39.5) / 5
        self.assertAlmostEqual(report['bland_altman']['bias'], expected)
        self.assertAlmostEqual(report['tost']['mean_difference'], expected)
        self.assertIn('80.5% CI (TOST)', report['summary'])
        self.assertIn('TOST margin\t', self.compare(fmt='tsv'))

    def test_deming_ratio_and_interval_not_point_gate(self):
        report = self.compare('--lambda', '1e20')
        self.assertAlmostEqual(report['deming']['slope'], .98)  # OLS limit as x error vanishes
        report = self.compare('--slope-tolerance', '.05', status=1)
        self.assertTrue(report['tost']['equivalent'])
        self.assertGreater(report['deming']['slope'], .95)
        self.assertLess(report['deming']['slope_ci95'][0], .95)
        self.assertIn('Deming slope', report['findings'][0])
        self.compare('--slope-tolerance', '.2')
        self.compare('--slope-tolerance', '0', status=1)

    def test_incomplete_jackknife_cannot_clear_a_slope_limit(self):
        for rows in ['1,1\n1,2\n2,2', '1,1\n1,2\n1,3\n2,4']:
            with self.subTest(rows=rows):
                report = self.compare('--slope-tolerance', '10', margin='10', status=1,
                                      data='reference,test\n' + rows)
                self.assertTrue(report['tost']['equivalent'])
                self.assertEqual(report['deming']['slope_ci95'], [None, None])
                self.assertIn('unavailable', ' '.join(report['findings']))

    def test_exact_trend_is_flagged_even_without_an_estimable_p_value(self):
        report = self.compare(data='reference,test\n1,2\n2,4\n3,6\n4,8\n5,10',
                              margin='10', status=1)
        self.assertTrue(report['tost']['equivalent'])
        self.assertIsNone(report['bland_altman']['proportional_bias']['p_value'])
        self.assertIn('trend', report['findings'][0])

    def test_passing_bablok_requires_supported_ranks_and_distinct_references(self):
        self.assertEqual(self.compare()['passing_bablok']['slope_ci95'], [.9, 1.1])
        report = self.compare(data='reference,test\n1,1\n2,3\n3,2\n4,4\n5,5\n6,6')
        self.assertEqual(report['passing_bablok']['n_slopes'], 14)  # exclude one slope of -1
        for data in [PAIRS.replace('20,21', '10,21'),
                     'reference,test\n1,1\n2,4\n3,2\n4,5\n5,6',
                     'reference,test\n1,5\n2,4\n3,3\n4,2\n5,1']:
            with self.subTest(data=data):
                self.assertIsNone(self.compare(data=data, margin='100')['passing_bablok'])


if __name__ == '__main__':
    unittest.main()
