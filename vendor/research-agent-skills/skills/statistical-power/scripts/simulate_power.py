# Modified by pi-workbench: validate decisions and inputs, track fit diagnostics, bound sample-size search.
"""Monte Carlo power for designs with no closed-form formula.

Closed-form power covers a handful of standard tests. For anything else --
logistic/Poisson regression, mixed-effects models, cluster-randomized trials,
survival analysis, mediation, interactions -- you estimate power by simulation:

    1. simulate a dataset under the assumed truth
    2. analyze it with the EXACT test/model you will use on real data
    3. repeat many times; power = fraction of replicates that reach significance

This module provides the harness (`simulate_power`, `find_sample_size`) plus four
worked, runnable examples. Copy an example and swap in your own data-generating
process and analysis -- that is the intended workflow.

Requires: numpy, scipy, statsmodels. The survival example also needs lifelines.
"""

from __future__ import annotations

import math
import warnings
from collections import Counter
from dataclasses import dataclass, field
from numbers import Integral, Real

import numpy as np


@dataclass
class PowerEstimate:
    power: float
    n_sims: int
    n: int
    ci_low: float
    ci_high: float
    n_failures: int = 0
    failure_reasons: dict[str, int] = field(default_factory=dict)
    n_warned: int = 0
    warning_counts: dict[str, int] = field(default_factory=dict)

    def __str__(self):
        return (f"n={self.n}: power={self.power:.3f} "
                f"(95% MC CI {self.ci_low:.3f}-{self.ci_high:.3f}, {self.n_sims} sims; "
                f"{self.n_failures} failed, {self.n_warned} warned)")


class SimulationFitError(RuntimeError):
    """Expected fit failure; this replicate remains in the power denominator."""


def _check_count(name, value, minimum=1):
    if isinstance(value, bool) or not isinstance(value, Integral) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")


def _check_finite(**parameters):
    for name, value in parameters.items():
        if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value):
            raise ValueError(f"{name} must be a finite real number")


def _check_alpha(alpha):
    _check_finite(alpha=alpha)
    if not 0 < alpha < 1:
        raise ValueError("alpha must lie strictly between 0 and 1")


def _reject(pvalue, alpha):
    if not 0 <= pvalue <= 1:
        raise SimulationFitError("invalid p-value")
    return bool(pvalue < alpha)


def _fit_decision(fit, coefficient, alpha):
    """Convert known statsmodels fit failures only; let coding errors surface."""
    from statsmodels.tools.sm_exceptions import (
        HessianInversionWarning, PerfectSeparationError, PerfectSeparationWarning,
    )

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", PerfectSeparationWarning)
            warnings.simplefilter("error", HessianInversionWarning)
            result = fit()
            converged = (result.converged if hasattr(result, "converged")
                         else result.mle_retvals.get("converged", False))
            if not converged:
                raise SimulationFitError("nonconvergence")
            return _reject(result.pvalues[coefficient], alpha)
    except (np.linalg.LinAlgError, FloatingPointError, PerfectSeparationError,
            PerfectSeparationWarning, HessianInversionWarning) as exc:
        raise SimulationFitError(type(exc).__name__) from exc


def _wilson_ci(k, n, z=1.96):
    """Wilson score interval for a proportion -- the right CI for a simulated rate."""
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    denom = 1 + z**2 / n
    center = (p + z**2 / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def simulate_power(gen_and_test, n, n_sims=2000, alpha=0.05, seed=0):
    """Estimate power at sample size `n`.

    gen_and_test(n, rng) -> bool : build a dataset of size n under the assumed
        effect, run the planned analysis, and return True iff it is significant.
        It receives a numpy Generator `rng` so results are reproducible and each
        replicate uses fresh draws. Apply alpha in the callback; the harness
        validates but does not forward it. Return a bool or numpy.bool_, never
        a p-value. Raise SimulationFitError only for an anticipated fit failure:
        it counts as a non-rejection. All other exceptions propagate.

    Returns a PowerEstimate including a Wilson confidence interval, so you can
    tell whether 0.81 vs 0.79 is real or just simulation noise.
    """
    _check_count("n", n)
    _check_count("n_sims", n_sims)
    _check_alpha(alpha)
    n_sims = int(n_sims)
    rng = np.random.default_rng(seed)
    hits = n_warned = 0
    failures = Counter()
    warning_counts = Counter()
    for _ in range(n_sims):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            try:
                rejected = gen_and_test(n, rng)
            except SimulationFitError as exc:
                failures[str(exc) or "unspecified fit failure"] += 1
                rejected = False
        if caught:
            n_warned += 1
            warning_counts.update(w.category.__name__ for w in caught)
        if not isinstance(rejected, (bool, np.bool_)):
            raise TypeError("gen_and_test must return a boolean decision, not a p-value")
        if rejected:
            hits += 1
    lo, hi = _wilson_ci(hits, n_sims)
    return PowerEstimate(power=hits / n_sims, n_sims=n_sims, n=n,
                         ci_low=lo, ci_high=hi, n_failures=sum(failures.values()),
                         failure_reasons=dict(failures), n_warned=n_warned,
                         warning_counts=dict(warning_counts))


def find_sample_size(gen_and_test, target_power=0.80, n_sims=2000, alpha=0.05,
                     lo=10, hi=2000, seed=0, verbose=True):
    """Smallest n reaching target_power, via bisection over n.

    Assumes roughly monotone power. Uses a fixed seed per n; increase n_sims
    near the boundary if the curve is noisy. The initial hi can grow up to
    1,000,000. Returns (n, PowerEstimate) or raises RuntimeError if the estimate
    still misses the target at that limit.
    """
    limit = 1_000_000
    _check_count("lo", lo)
    _check_count("hi", hi)
    _check_finite(target_power=target_power)
    if not lo <= hi <= limit:
        raise ValueError(f"require lo <= hi <= {limit}")
    if not 0 < target_power <= 1:
        raise ValueError("target_power must be in (0, 1]")

    lo, hi = int(lo), int(hi)
    while True:
        est_hi = simulate_power(gen_and_test, hi, n_sims, alpha, seed)
        if est_hi.power >= target_power:
            break
        if hi == limit:
            raise RuntimeError(f"target power {target_power:g} not reached at {est_hi}")
        lo, hi = hi + 1, min(hi * 2, limit)

    best = est_hi
    while lo < hi:
        mid = (lo + hi) // 2
        est = simulate_power(gen_and_test, mid, n_sims, alpha, seed)
        if verbose:
            print(est)
        if est.power >= target_power:
            hi, best = mid, est
        else:
            lo = mid + 1
    return hi, best


# ========================================================================== #
# Worked examples -- run this file directly to see them.
# Each is a `gen_and_test(n, rng)` you can adapt.
# ========================================================================== #

def example_two_group_difference(effect=0.5, sd=1.0, alpha=0.05):
    """Two-group difference in means (sanity check vs. the closed-form t-test)."""
    from scipy import stats
    _check_alpha(alpha)
    _check_finite(effect=effect, sd=sd)
    if sd <= 0:
        raise ValueError("sd must be positive")

    def gen_and_test(n, rng):  # n per group
        _check_count("n per group", n, 2)
        a = rng.normal(0.0, sd, n)
        b = rng.normal(effect, sd, n)
        _, p = stats.ttest_ind(a, b)
        return _reject(p, alpha)

    return gen_and_test


def example_logistic_regression(beta=0.8, base_rate=0.2, x_sd=1.0, alpha=0.05):
    """Power for a single coefficient in logistic regression.

    beta is the log-odds change per unit of x (SD x_sd).
    base_rate is the event probability when x = 0.
    """
    import statsmodels.api as sm
    from scipy.special import expit

    _check_alpha(alpha)
    _check_finite(beta=beta, base_rate=base_rate, x_sd=x_sd)
    if not 0 < base_rate < 1 or x_sd <= 0:
        raise ValueError("base_rate must lie in (0, 1) and x_sd must be positive")

    intercept = math.log(base_rate / (1 - base_rate))

    def gen_and_test(n, rng):
        _check_count("n observations", n, 3)
        x = rng.normal(0, x_sd, n)
        logit = intercept + beta * x
        p = expit(logit)
        y = rng.binomial(1, p)
        X = sm.add_constant(x)
        return _fit_decision(lambda: sm.Logit(y, X).fit(disp=0), 1, alpha)

    return gen_and_test


def example_cluster_randomized(effect=0.3, icc=0.05, cluster_size=20,
                               resid_sd=1.0, alpha=0.05):
    """Cluster-randomized trial: clusters (not individuals) are randomized.

    Ignoring the clustering (analyzing individuals as independent) would badly
    overstate power -- that is pseudoreplication. Here `n` is the number of
    clusters PER ARM; the analysis is a mixed model with a random cluster intercept.
    """
    import statsmodels.formula.api as smf
    import pandas as pd

    _check_alpha(alpha)
    _check_finite(effect=effect, icc=icc, resid_sd=resid_sd)
    _check_count("cluster_size", cluster_size, 2)
    if not 0 <= icc < 1 or resid_sd <= 0:
        raise ValueError("icc must lie in [0, 1) and resid_sd must be positive")

    # split total variance into between-cluster (tau^2) and residual by the ICC
    tau = math.sqrt(icc * resid_sd**2 / (1 - icc)) if icc > 0 else 0.0

    def gen_and_test(n, rng):  # n clusters per arm
        _check_count("n clusters per arm", n, 2)
        rows = []
        cid = 0
        for arm in (0, 1):
            for _ in range(n):
                u = rng.normal(0, tau)  # cluster random effect
                for _ in range(cluster_size):
                    y = effect * arm + u + rng.normal(0, resid_sd)
                    rows.append((y, arm, cid))
                cid += 1
        df = pd.DataFrame(rows, columns=["y", "arm", "cluster"])
        return _fit_decision(lambda: smf.mixedlm("y ~ arm", df, groups=df["cluster"]).fit(),
                             "arm", alpha)

    return gen_and_test


def example_linear_mixed_repeated(effect=0.4, n_timepoints=3, subj_sd=0.7,
                                  resid_sd=1.0, alpha=0.05):
    """Repeated-measures: a linear time trend within subjects, random intercepts.

    `n` is the number of subjects; each is measured at n_timepoints occasions.
    `effect` is the slope per time unit. Tests whether the time slope != 0.
    """
    import statsmodels.formula.api as smf
    import pandas as pd

    _check_alpha(alpha)
    _check_finite(effect=effect, subj_sd=subj_sd, resid_sd=resid_sd)
    _check_count("n_timepoints", n_timepoints, 2)
    if subj_sd < 0 or resid_sd <= 0:
        raise ValueError("subj_sd must be nonnegative and resid_sd must be positive")

    def gen_and_test(n, rng):  # n subjects
        _check_count("n subjects", n, 2)
        rows = []
        for s in range(n):
            b0 = rng.normal(0, subj_sd)
            for t in range(n_timepoints):
                y = b0 + effect * t + rng.normal(0, resid_sd)
                rows.append((y, t, s))
        df = pd.DataFrame(rows, columns=["y", "time", "subj"])
        return _fit_decision(lambda: smf.mixedlm("y ~ time", df, groups=df["subj"]).fit(),
                             "time", alpha)

    return gen_and_test


if __name__ == "__main__":
    print("== two-group difference (compare to closed-form t-test n/group=64) ==")
    g = example_two_group_difference(effect=0.5)
    print(simulate_power(g, n=64, n_sims=2000))

    print("\n== logistic regression, beta=0.8 ==")
    g = example_logistic_regression(beta=0.8, base_rate=0.2)
    print(simulate_power(g, n=150, n_sims=1000))

    print("\n== search: subjects needed for repeated-measures slope=0.4 ==")
    g = example_linear_mixed_repeated(effect=0.4, n_timepoints=3)
    n, est = find_sample_size(g, target_power=0.80, n_sims=500, lo=10, hi=60,
                              verbose=False)
    print(f"-> need ~{n} subjects ({est})")
