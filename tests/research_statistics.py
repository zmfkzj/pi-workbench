"""Run with python -B tests/research_statistics.py using the research stats stack."""

import io
import subprocess
import sys
import unittest
import warnings
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pandas as pd

SKILLS = Path(__file__).resolve().parents[1] / 'vendor/research-agent-skills/skills'
for skill in ('statistical-power', 'experimental-design', 'statistical-analysis'):
    sys.path.insert(0, str(SKILLS / skill / 'scripts'))

# Keep solver and plotting imports local: each class can run in its own skill environment.
import simulate_power as simulation
from randomization import (block_randomization, cluster_randomization, simple_randomization,
                           stratified_block_randomization)
from simulate_power import find_sample_size


class CorrelationPower(unittest.TestCase):
    def test_null_and_signed_tails(self):
        from power import power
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
        from power import mde, power, sample_size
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
        from power import mde, power, sample_size
        with self.assertRaises(ValueError):
            power('correlation', .3, nobs=100, alternative='unknown')
        with self.assertRaises(ValueError):
            mde('correlation', nobs=3, alternative='smaller')
        with self.assertRaises(ValueError):
            sample_size('correlation', .3, power=.01, alpha=.05, alternative='larger')


class SimulationSearch(unittest.TestCase):
    def test_decisions_must_be_booleans_not_p_values(self):
        for value in (.8, 0, 1, None, np.nan, np.array([True])):
            with self.subTest(value=value), self.assertRaises(TypeError):
                simulation.simulate_power(lambda n, rng: value, 30, n_sims=5)
        for decision in (False, True, np.bool_(False), np.bool_(True)):
            result = simulation.simulate_power(lambda n, rng: decision, np.int64(30), n_sims=5)
            self.assertEqual(result.power, float(decision))
            self.assertEqual((result.n_failures, result.n_warned), (0, 0))

    def test_invalid_simulation_parameters_do_not_run_callback(self):
        for key, values in [('n', (0, -1, True, 1.5)), ('n_sims', (0, np.bool_(True), 1.5)),
                            ('alpha', (0, 1, np.nan, np.inf, '0.05'))]:
            for value in values:
                kwargs = {'n': 30, 'n_sims': 1, key: value}
                with self.subTest(**kwargs), self.assertRaises(ValueError):
                    simulation.simulate_power(lambda n, rng: self.fail('callback ran'), **kwargs)

    def test_fit_failures_stay_in_denominator_and_warnings_are_counted_separately(self):
        outcomes = iter([True, False, None, None])

        def callback(n, rng):
            outcome = next(outcomes)
            if outcome is not False:
                warnings.warn('first', RuntimeWarning)
                warnings.warn('second', RuntimeWarning)
            if outcome is None:
                raise simulation.SimulationFitError('singular')
            return outcome

        result = simulation.simulate_power(callback, 30, n_sims=4)
        self.assertEqual((result.power, result.n_sims), (.25, 4))
        self.assertEqual((result.n_failures, result.failure_reasons), (2, {'singular': 2}))
        self.assertEqual((result.n_warned, result.warning_counts), (3, {'RuntimeWarning': 6}))
        self.assertAlmostEqual(result.ci_low, .045586063)
        self.assertAlmostEqual(result.ci_high, .699363947)

    def test_model_fit_failures_do_not_hide_programming_errors(self):
        import statsmodels.api as sm
        from statsmodels.tools.sm_exceptions import PerfectSeparationWarning

        def separated(*args, **kwargs):
            warnings.warn('separation', PerfectSeparationWarning)

        callback = simulation.example_logistic_regression()
        with patch.object(sm, 'Logit') as logit:
            logit.return_value.fit.side_effect = [
                np.linalg.LinAlgError(), SimpleNamespace(mle_retvals={'converged': False}),
                SimpleNamespace(converged=True, pvalues=[.1, np.nan]),
                SimpleNamespace(mle_retvals={'converged': True}, pvalues=[.1, .01]),
                KeyError('typo')]
            result = simulation.simulate_power(callback, 30, n_sims=4)
            self.assertEqual(result.power, .25)
            self.assertEqual(result.failure_reasons,
                             {'LinAlgError': 1, 'nonconvergence': 1, 'invalid p-value': 1})
            with self.assertRaisesRegex(KeyError, 'typo'):
                simulation.simulate_power(callback, 30, n_sims=1)
            logit.return_value.fit.side_effect = separated
            result = simulation.simulate_power(callback, 30, n_sims=1)
            self.assertEqual(result.failure_reasons, {'PerfectSeparationWarning': 1})

    def test_example_parameters_and_minimum_sizes(self):
        for factory, bad, too_small in [
            (simulation.example_two_group_difference, {'sd': 0, 'effect': np.inf}, 1),
            (simulation.example_logistic_regression, {'beta': np.nan, 'base_rate': 1, 'x_sd': -1}, 2),
            (simulation.example_cluster_randomized, {'icc': -1, 'cluster_size': 1, 'resid_sd': 0}, 1),
            (simulation.example_linear_mixed_repeated, {'subj_sd': -1, 'n_timepoints': 2.5}, 1),
        ]:
            for key, value in {**bad, 'alpha': np.nan}.items():
                with self.subTest(factory=factory, key=key), self.assertRaises(ValueError):
                    factory(**{key: value})
            with self.assertRaises(ValueError):
                simulation.simulate_power(factory(), too_small, n_sims=1)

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
        for kwargs in ({'hi': 0}, {'lo': 31, 'hi': 30}, {'hi': 1_000_001}, {'n_sims': 0},
                       {'alpha': 1}, {'target_power': True}, {'target_power': np.nan}):
            with self.assertRaises(ValueError):
                find_sample_size(lambda n, rng: self.fail('invalid search started'), **kwargs)


class Randomization(unittest.TestCase):
    def test_all_randomizers_reject_ambiguous_arms(self):
        for randomize, units in [(simple_randomization, 4), (block_randomization, 4),
                                 (stratified_block_randomization, ['B', 'A'] * 2),
                                 (cluster_randomization, 4)]:
            for arms in ([], ['A'], ['A', 'A'], ['A', None], ['A', np.nan], ['A', pd.NA],
                         ['A', '  '], ['A', ['B']]):
                with self.subTest(randomize=randomize, arms=arms), self.assertRaises(ValueError):
                    randomize(units, arms=arms)

    def test_cluster_ids_are_distinct_and_present(self):
        for invalid in ('site', None, np.nan, pd.NA, '  ', ['B']):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                cluster_randomization(['site', invalid])
        self.assertEqual(cluster_randomization(['B', 'A']).cluster_id.tolist(), ['B', 'A'])

    def test_invalid_counts_and_ratio_weights(self):
        for invalid in (-1, True, np.bool_(True)):
            with self.assertRaises(ValueError):
                simple_randomization(invalid)
            with self.assertRaises(ValueError):
                cluster_randomization(invalid)
        for weight in (0, .5, np.bool_(True), None, np.nan, np.inf):
            with self.subTest(weight=weight), self.assertRaises(ValueError):
                block_randomization(6, ratio=(weight, 1))
        schedule = cluster_randomization(np.int64(6), ratio=(2, 1))
        self.assertEqual(schedule.arm.value_counts().to_dict(), {'treatment': 4, 'control': 2})

    def test_numeric_and_text_arm_labels_do_not_collapse(self):
        result = simple_randomization(8, arms=[1, '1'], seed=1)
        self.assertEqual(result.arm.tolist(), ['1', '1', 1, '1', 1, 1, '1', 1])

    def test_interleaved_strata_preserve_historical_seed_order(self):
        result = stratified_block_randomization(['B', 'A'] * 4, seed=1)
        self.assertEqual(result.arm.tolist(), ['control', 'control', 'treatment', 'treatment',
                                              'control', 'treatment', 'treatment', 'control'])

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
        import pingouin as pg
        from scipy import stats
        guide = (SKILLS / 'statistical-analysis/SKILL.md').read_text(encoding='utf-8')
        self.assertIn('pg.ttest(group_a, group_b, correction=True)', guide)
        a, b = [1, 2, 3, 4], [10, 20, 30, 40]
        welch = pg.ttest(a, b, correction=True).iloc[0]
        reference = stats.ttest_ind(a, b, equal_var=False)
        self.assertAlmostEqual(welch.dof, reference.df)
        self.assertAlmostEqual(welch.p_val, reference.pvalue)
        self.assertEqual(pg.ttest(a, b, correction='auto').iloc[0].dof, 6)

    def test_shapiro_has_three_outcomes(self):
        import assumption_checks as checks
        for data in ([], [1, 2], [1, 2, np.nan], [3, 3, 3], [1, 2, np.inf]):
            result = checks.check_normality(data, plot=False)
            self.assertIsNone(result['is_normal'])
            self.assertIn('indeterminate', result['interpretation'])
        self.assertTrue(checks.check_normality([1, 2, 3, 4], plot=False)['is_normal'])
        self.assertFalse(checks.check_normality([0] * 9 + [100], plot=False)['is_normal'])

    def test_group_and_overall_summaries_preserve_indeterminate_checks(self):
        import assumption_checks as checks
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
        import assumption_checks as checks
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
        import assumption_checks as checks
        import statsmodels.api as sm
        model = sm.OLS([1., 2.], sm.add_constant([0., 1.])).fit()
        diagnostics = checks.check_regression_diagnostics(model, plot=False)
        self.assertIsNone(diagnostics['residual_normality']['ok'])
        self.assertIn('Shapiro-Wilk', diagnostics['indeterminate'])
        self.assertIn('Indeterminate', diagnostics['interpretation'])
        self.assertEqual(diagnostics['issues'], [])


if __name__ == '__main__':
    unittest.main()
