"""Run with python -B tests/research_statistics.py using the research stats stack."""

import io
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np
import pandas as pd
import pingouin as pg
import statsmodels.api as sm
from scipy import stats

SKILLS = Path(__file__).resolve().parents[1] / 'vendor/research-agent-skills/skills'
for skill in ('statistical-power', 'experimental-design', 'statistical-analysis'):
    sys.path.insert(0, str(SKILLS / skill / 'scripts'))

import assumption_checks as checks
from power import mde, power, sample_size
from randomization import block_randomization, stratified_block_randomization
from simulate_power import find_sample_size


class CorrelationPower(unittest.TestCase):
    def test_null_and_signed_tails(self):
        for alt, sign in [('larger', 1), ('smaller', -1)]:
            with self.subTest(alt=alt):
                self.assertAlmostEqual(power('correlation', 0, nobs=100, alternative=alt), .05)
                self.assertAlmostEqual(power('correlation', sign * .3, nobs=100, alternative=alt),
                                       .919775183614, places=10)
                self.assertAlmostEqual(power('correlation', -sign * .3, nobs=100, alternative=alt),
                                       .000001344373, places=10)
        for r in (-.3, .3):
            self.assertAlmostEqual(power('correlation', r, nobs=100), .86180215419)

    def test_directional_planning_round_trip(self):
        for alt, r in [('larger', .3), ('smaller', -.3)]:
            with self.subTest(alt=alt):
                n = sample_size('correlation', r, alternative=alt)
                self.assertEqual(n, 68)
                self.assertGreaterEqual(power('correlation', r, nobs=n, alternative=alt), .8)
                self.assertLess(power('correlation', r, nobs=n - 1, alternative=alt), .8)
                effect = mde('correlation', nobs=100, alternative=alt)
                self.assertGreater(effect * r, 0)
                self.assertAlmostEqual(power('correlation', effect, nobs=100, alternative=alt), .8)
                self.assertEqual(sample_size('correlation', effect, alternative=alt), 100)
                for invalid in (0, -r, 1, -1, np.nan):
                    with self.assertRaises(ValueError):
                        sample_size('correlation', invalid, alternative=alt)

    def test_invalid_inputs_are_not_assumed_one_sided(self):
        with self.assertRaises(ValueError):
            power('correlation', .3, nobs=100, alternative='unknown')
        with self.assertRaises(ValueError):
            mde('correlation', nobs=3, alternative='smaller')
        with self.assertRaises(ValueError):
            sample_size('correlation', .3, power=.01, alpha=.05, alternative='larger')


class SimulationSearch(unittest.TestCase):
    def test_unattainable_target_fails_at_cap(self):
        visited = []

        def never(n, rng):
            visited.append(n)
            return False

        with self.assertRaisesRegex(RuntimeError, 'target power'):
            find_sample_size(never, n_sims=10, verbose=False)
        self.assertEqual(max(visited), 1_000_000)

    def test_success_requires_passing_estimate_including_at_cap(self):
        for threshold in (10, 73, 1_000_000):
            n, estimate = find_sample_size(lambda n, rng: n >= threshold, hi=20,
                                           n_sims=10, verbose=False)
            self.assertEqual(n, threshold)
            self.assertEqual(estimate.n, n)
            self.assertGreaterEqual(estimate.power, .8)

    def test_invalid_limits_do_not_start_search(self):
        for kwargs in ({'hi': 0}, {'lo': 31, 'hi': 30}, {'hi': 1_000_001}, {'n_sims': 0}):
            with self.assertRaises(ValueError):
                find_sample_size(lambda n, rng: self.fail('invalid search started'), **kwargs)


class Randomization(unittest.TestCase):
    def test_interleaved_unit_ids_and_balance(self):
        labels = ['B', 'A', 'B', 'A'] * 2
        schedule = stratified_block_randomization(labels, block_size=2, seed=42)
        self.assertEqual(schedule.unit_id.tolist(), list(range(1, 9)))
        self.assertEqual(schedule.stratum.tolist(), labels)
        for _, block in schedule.groupby(['stratum', 'block']):
            self.assertCountEqual(block.arm, ['treatment', 'control'])
        pd.testing.assert_frame_equal(schedule, stratified_block_randomization(labels, block_size=2, seed=42))

    def test_count_mode_generates_ids_in_dict_order(self):
        schedule = stratified_block_randomization({'B': 2, 'A': 3})
        self.assertEqual(schedule.stratum.tolist(), ['B', 'B', 'A', 'A', 'A'])
        self.assertEqual(schedule.unit_id.tolist(), [1, 2, 3, 4, 5])

    def test_missing_labels_and_invalid_counts_rejected(self):
        for missing in (None, np.nan, pd.NA, '  '):
            with self.assertRaises(ValueError):
                stratified_block_randomization(['B', 'A', missing, 'B', 'A'])
            with self.assertRaises(ValueError):
                stratified_block_randomization({missing: 1})
        for count in (-1, 2.5, True):
            with self.assertRaises(ValueError):
                stratified_block_randomization({'B': count})

    def test_invalid_block_sizes_cannot_hang(self):
        # Isolate the formerly infinite loops so a regression fails on timeout.
        subprocess.run([sys.executable, '-B', '-c', '''
from randomization import block_randomization
for size in (0, -2):
    try:
        block_randomization(12, block_size=size)
    except ValueError:
        continue
    raise AssertionError(size)
'''], cwd=SKILLS / 'experimental-design/scripts', timeout=10, check=True)
        for size in (3, True, 2.5):
            with self.assertRaises(ValueError):
                block_randomization(12, block_size=size)


class StatisticalAnalysis(unittest.TestCase):
    def test_welch_example_even_with_equal_group_sizes(self):
        guide = (SKILLS / 'statistical-analysis/SKILL.md').read_text(encoding='utf-8')
        self.assertIn('pg.ttest(group_a, group_b, correction=True)', guide)
        a, b = [1, 2, 3, 4], [10, 20, 30, 40]
        welch = pg.ttest(a, b, correction=True).iloc[0]
        reference = stats.ttest_ind(a, b, equal_var=False)
        self.assertAlmostEqual(welch.dof, reference.df)
        self.assertAlmostEqual(welch.p_val, reference.pvalue)
        self.assertEqual(pg.ttest(a, b, correction='auto').iloc[0].dof, 6)

    def test_shapiro_has_three_outcomes(self):
        for data in ([], [1, 2], [1, 2, np.nan], [3, 3, 3], [1, 2, np.inf]):
            result = checks.check_normality(data, plot=False)
            self.assertIsNone(result['is_normal'])
            self.assertIn('indeterminate', result['interpretation'])
        self.assertTrue(checks.check_normality([1, 2, 3, 4], plot=False)['is_normal'])
        self.assertFalse(checks.check_normality([0] * 9 + [100], plot=False)['is_normal'])

    def test_group_and_overall_summaries_preserve_indeterminate_checks(self):
        df = pd.DataFrame({'value': [1, 2, 3, 4], 'group': ['a', 'a', 'b', 'b']})
        output = io.StringIO()
        with redirect_stdout(output):
            grouped = checks.comprehensive_assumption_check(df, 'value', 'group', plot=False)
            single = checks.comprehensive_assumption_check(df.iloc[:2], 'value', plot=False)
        self.assertEqual(grouped['normality_per_group']['Normal'].tolist(), ['Indeterminate'] * 2)
        self.assertIsNone(grouped['homogeneity']['is_homogeneous'])
        self.assertIsNone(single['normality']['is_normal'])
        self.assertIn('indeterminate', output.getvalue())
        self.assertNotRegex(output.getvalue(), 'violated|non-parametric|assumptions met')

    def test_unavailable_group_does_not_mask_other_groups(self):
        df = pd.DataFrame({'value': [np.nan, 1, 2, 3, 4] + [0] * 9 + [100],
                           'group': ['a'] + ['b'] * 4 + ['c'] * 10})
        output = io.StringIO()
        with redirect_stdout(output):
            result = checks.comprehensive_assumption_check(df, 'value', 'group', plot=False)
            missing = checks.comprehensive_assumption_check(df.iloc[:1], 'value', plot=False)
        self.assertEqual(result['normality_per_group']['Normal'].tolist(), ['Indeterminate', 'Yes', 'No'])
        self.assertIsNone(result['homogeneity']['is_homogeneous'])
        self.assertIn('Normality rejected', output.getvalue())
        self.assertIsNone(missing['normality']['is_normal'])
        self.assertIsNone(missing['outliers']['n_outliers'])

    def test_regression_does_not_clear_or_reject_unavailable_checks(self):
        model = sm.OLS([1., 2.], sm.add_constant([0., 1.])).fit()
        diagnostics = checks.check_regression_diagnostics(model, plot=False)
        self.assertIsNone(diagnostics['residual_normality']['ok'])
        self.assertIn('Shapiro-Wilk', diagnostics['indeterminate'])
        self.assertIn('Indeterminate', diagnostics['interpretation'])
        self.assertEqual(diagnostics['issues'], [])


if __name__ == '__main__':
    unittest.main()
