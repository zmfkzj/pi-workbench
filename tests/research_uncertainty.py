"""Run with python -B tests/research_uncertainty.py (pint, uncertainties, numpy, scipy)."""

import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / 'vendor/research-agent-skills/skills/uncertainty-and-units/scripts'
PROPAGATE = 'propagate_uncertainty.py'
BUDGET = 'uncertainty_budget.py'
PAIR = ('--expression', 'x-y', '--variable', 'x=10,2', '--variable', 'y=4,3')


class UncertaintyCLI(unittest.TestCase):
    def cli(self, script, *args, spec=None, error=None):
        with tempfile.TemporaryDirectory() as directory:
            if spec is not None:
                path = Path(directory) / 'model.json'
                path.write_text(spec if isinstance(spec, str) else json.dumps(spec), encoding='utf-8')
                args += ('--spec', str(path))
            run = subprocess.run([sys.executable, '-B', SCRIPTS / script, *args], cwd=directory,
                                 capture_output=True, text=True, timeout=30)
        if error is not None:
            self.assertEqual(run.returncode, 2, run.stderr)
            self.assertEqual(run.stdout, '')
            self.assertNotIn('Traceback', run.stderr)
            self.assertIn(error, run.stderr)
            return
        self.assertEqual(run.returncode, 0, run.stderr)
        return run.stdout if 'markdown' in args else json.loads(run.stdout)

    def test_signed_covariance_and_fixed_trial_agreement(self):
        result = self.cli(PROPAGATE, *PAIR, '--correlation', 'x,y=0.5', '--trials', '50000',
                          '--seed', '22', '--significant-digits', '1')
        gum, mc = result['gum_framework'], result['monte_carlo']
        self.assertEqual(gum['value'], 6)
        self.assertEqual(gum['independent_variance'], 13)
        self.assertEqual(gum['covariance_term'], -6)
        self.assertAlmostEqual(gum['combined_standard_uncertainty'], math.sqrt(7))
        self.assertAlmostEqual(gum['expanded_uncertainty'], 1.95996398454 * math.sqrt(7))
        self.assertIsNone(gum['effective_degrees_of_freedom'])
        self.assertAlmostEqual(mc['standard_uncertainty'], math.sqrt(7), delta=.05)
        self.assertIs(mc['numerical_stability_verified'], False)
        self.assertIs(result['validation']['endpoint_agreement'], True)
        self.assertIsNone(result['validation']['gum_framework_validated'])

    def test_singular_psd_including_perfect_anticorrelation(self):
        for r, expression in [(1, 'x-y'), (-1, 'x+y')]:
            with self.subTest(r=r):
                result = self.cli(PROPAGATE, '--trials', '1000', spec={
                    'expression': expression,
                    'variables': [{'name': name, 'value': 0, 'u': 1} for name in 'xy'],
                    'correlations': [['x', 'y', r]],
                })
                self.assertEqual(result['gum_framework']['combined_standard_uncertainty'], 0)
                self.assertEqual(result['monte_carlo']['standard_uncertainty'], 0)
                self.assertIsNone(result['validation']['endpoint_agreement'])
                self.assertIsNone(result['validation']['gum_framework_validated'])

    def test_indefinite_matrix_despite_positive_model_variance(self):
        # Every pair is legal and Var(x+y+z) = 4.8, but the matrix has eigenvalue -0.8.
        for mode in [('--no-monte-carlo',), ('--trials', '1000')]:
            with self.subTest(mode=mode):
                self.cli(PROPAGATE, *mode, '--expression', 'x+y+z', '--variable', 'x=0,1',
                         '--variable', 'y=0,1', '--variable', 'z=0,1', '--correlation', 'x,y=.9',
                         '--correlation', 'x,z=.9', '--correlation', 'y,z=-.9', error='positive semidefinite')

    def test_invalid_pairs_from_cli_and_json(self):
        for pair, error in [('x,y=nan', 'finite'), ('x,y=inf', 'finite'), ('x,y=-1.1', '[-1, 1]')]:
            with self.subTest(pair=pair):
                self.cli(PROPAGATE, *PAIR, '--no-monte-carlo', '--correlation', pair, error=error)
        for spec, error in [({'correlations': [['x', 'x', 1]]}, 'itself'),
                            ('{"correlations":[["x","y",1e999]]}', 'finite'),
                            ({'correlations': [['x', 'y', True]]}, 'number'),
                            ({'correlations': [['x', 'y', 0], ['y', 'x', .3]]}, 'conflicting'),
                            ('{"correlations":[],"correlations":[]}', 'duplicate JSON key'),
                            ({'correlation_matrix': [[1, .4], [.4, 1]]}, 'pairs')]:
            with self.subTest(spec=spec):
                self.cli(PROPAGATE, *PAIR, '--no-monte-carlo', spec=spec, error=error)

    def test_correlated_model_restrictions(self):
        common = ('--expression', 'x+y', '--variable', 'x=1,1', '--correlation', 'x,y=.3')
        self.cli(PROPAGATE, *common, '--variable', 'y=1,0', '--no-monte-carlo', error='positive uncertainty')
        for mode in [('--no-monte-carlo',), ('--trials', '1000')]:
            self.cli(PROPAGATE, *common, '--variable', 'y=1,1,normal,4', *mode,
                     error='finite degrees of freedom')
        args = (*common, '--variable', 'y=1,1,rectangular')
        result = self.cli(PROPAGATE, *args, '--no-monte-carlo')
        self.assertAlmostEqual(result['gum_framework']['combined_standard_uncertainty'], math.sqrt(2.6))
        self.cli(PROPAGATE, *args, '--trials', '1000', error='jointly normal')

    def test_zero_correlation_keeps_independent_student_factor_and_fixed_pdfs(self):
        args = ('--expression', 'x+y', '--trials', '1000', '--seed', '42', '--correlation', 'x,y=0')
        finite = self.cli(PROPAGATE, *args, '--variable', 'x=1,1,normal,5', '--variable', 'y=1,1,normal,5')
        normal = self.cli(PROPAGATE, *args, '--variable', 'x=1,1', '--variable', 'y=1,1')
        self.assertAlmostEqual(finite['gum_framework']['effective_degrees_of_freedom'], 10)
        self.assertAlmostEqual(finite['gum_framework']['coverage_factor'], 2.228138852)
        self.assertEqual(finite['monte_carlo'], normal['monte_carlo'])
        self.assertIn('not sampled', ' '.join(finite['warnings']))

    def test_zero_linear_sensitivity_does_not_hide_nonlinear_spread(self):
        args = ('--expression', 'x**2', '--variable', 'x=0,1', '--trials', '50000', '--seed', '22')
        result = self.cli(PROPAGATE, *args)
        self.assertEqual(result['gum_framework']['combined_standard_uncertainty'], 0)
        self.assertAlmostEqual(result['monte_carlo']['mean'], 1, delta=.03)
        self.assertAlmostEqual(result['monte_carlo']['standard_uncertainty'], math.sqrt(2), delta=.05)
        self.assertEqual(result['validation']['numerical_tolerance'], .05)
        self.assertIs(result['validation']['endpoint_agreement'], False)
        self.assertIsNone(result['validation']['gum_framework_validated'])
        text = self.cli(PROPAGATE, *args, '--format', 'markdown')
        self.assertIn('DISAGREE', text)
        self.assertIn('not full JCGM validation', text)
        self.assertNotRegex(text, 'PASS|FAIL')

    def test_nonfinite_model_derivative_variance_or_monte_carlo_summary(self):
        for expression, value in [('x / 1e999', '1,1'), ('x * 1e308', '2,1'),
                                  ('sqrt(x)', '0,1'), ('x', '0,1e200')]:
            with self.subTest(expression=expression):
                self.cli(PROPAGATE, '--expression', expression, '--variable', f'x={value}',
                         '--no-monte-carlo', '--format', 'markdown', error='finite')
        self.cli(PROPAGATE, '--expression', '1e308+x', '--variable', 'x=1,1',
                 '--trials', '1000', '--format', 'markdown', error='Monte Carlo mean must be finite')
        self.cli(PROPAGATE, '--expression', 'x-x', '--variable', 'x=0,1e308,rectangular',
                 '--trials', '1000', error='cannot sample Monte Carlo inputs')
        self.cli(PROPAGATE, '--expression', 'x', '--variable', 'x=1,1e-200',
                 '--no-monte-carlo', error='variance underflow')

    def test_independent_budget_rejects_covariance_and_nonfinite_output(self):
        spec = {'components': [{'value': 3, 'type': 'A', 'dof': 9}, {'value': 4}]}
        budget = self.cli(BUDGET, spec=spec)
        self.assertAlmostEqual(budget['combined_standard_uncertainty'], 5)
        self.assertAlmostEqual(budget['effective_degrees_of_freedom'], 625 / 9)
        for field in ('correlations', 'covariance', 'covariance_matrix', 'correlation_matrix'):
            self.cli(BUDGET, spec={**spec, field: [[1, .4], [.4, 1]]}, error='independent')
        self.cli(BUDGET, '--format', 'markdown', spec={'components': [{'value': 1e308}]},
                 error='expanded uncertainty must be finite')

    def test_unit_conversion_and_plausibility_overflow(self):
        args = ('--unit', 'm', '--to', 'mm')
        converted = self.cli('convert_units.py', *args, '--value', '2', '--uncertainty', '.05')
        self.assertAlmostEqual(converted['value'], 2000)
        self.assertAlmostEqual(converted['uncertainty'], 50)
        self.cli('convert_units.py', *args, '--value', '1e308', error='converted value must be finite')
        self.cli('convert_units.py', *args, '--value', '2', '--uncertainty', '1e308',
                 error='propagated uncertainty must be finite')
        self.cli('check_plausibility.py', '--format', 'markdown', '--group', 'peclet',
                 '--quantity', 'velocity=1e308 m/s', '--quantity', 'length=10 m',
                 '--quantity', 'diffusivity=1 m**2/s', error='dimensionless result must be finite')
        self.cli('check_plausibility.py', '--format', 'markdown', '--scale', 'diffusion_time',
                 '--quantity', 'length=1e150 m', '--quantity', 'diffusivity=1e-20 m**2/s',
                 error='characteristic scale must be finite')
        self.cli('check_plausibility.py', '--format', 'markdown', '--quantity', 'diameter=1e308 m',
                 '--band', 'eukaryotic_cell_diameter=diameter', error='band magnitude must be finite')


if __name__ == '__main__':
    unittest.main()
