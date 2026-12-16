#!/usr/bin/env python3
# Modified by pi-workbench: validate comparison limits and report unavailable uncertainty.
"""Compare two analytical procedures for a transfer, bridging, or bias study.

Choose the regression according to the error model. Deming and Passing-Bablok
allow measurement error on both axes; OLS treats the reference as fixed.
Bland-Altman estimates individual agreement. Paired TOST tests whether mean
bias lies strictly inside a pre-stated margin; a non-significant paired t
result alone does not establish this.

    python3 compare_methods.py --input paired.csv --margin 2
    python3 compare_methods.py -i paired.csv --margin 2 --relative --lambda 1.0

Input columns: `reference` and `test` (paired results on the same samples).
An optional `sample` column labels the rows.

Exit codes: 0 equivalence demonstrated at the stated margin, 1 not demonstrated
or other findings, 2 bad input.
"""

from __future__ import annotations

import argparse
import math
import sys

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))

from _common import (  # noqa: E402
    EXIT_FINDINGS,
    EXIT_OK,
    InputError,
    add_common_args,
    bland_altman,
    deming,
    emit,
    finding,
    fit_linear,
    note,
    parse_rows,
    passing_bablok,
    read_input,
    require_columns,
    run_cli,
    t_cdf,
    to_float,
    tost_paired,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compare paired measurements: mean equivalence, agreement and regression."
    )
    parser.add_argument("--input", "-i", help="CSV/TSV/JSON with `reference` and `test`")
    parser.add_argument("--margin", type=float, required=True,
                        help="positive finite TOST margin for the mean paired difference "
                             "(absolute units, or %% when --relative is used)")
    parser.add_argument("--relative", action="store_true",
                        help="work in percent differences relative to the pair mean")
    parser.add_argument("--lambda", dest="lambda_ratio", type=float, default=1.0,
                        help="positive finite Deming error-variance ratio var(y error)/var(x error) -- test "
                             "procedure over comparative procedure. Default 1.0 means equal "
                             "precision. Estimate it as (SD of test replicates / SD of reference "
                             "replicates) squared")
    parser.add_argument("--alpha", type=float, default=0.05,
                        help="one-sided alpha for TOST, 0 < alpha < 0.5 (default 0.05)")
    parser.add_argument("--slope-tolerance", type=float, default=None,
                        help="require Deming slope 95%% CI inside 1 +/- this nonnegative tolerance")
    add_common_args(parser)
    args = parser.parse_args()
    if args.slope_tolerance is not None and not 0 <= args.slope_tolerance < math.inf:
        raise InputError("--slope-tolerance must be finite and non-negative")

    rows = parse_rows(read_input(args.input), args.input)
    require_columns(rows, ["reference", "test"])
    ref = [to_float(r["reference"], "reference", i) for i, r in enumerate(rows)]
    test = [to_float(r["test"], "test", i) for i, r in enumerate(rows)]
    n = len(ref)
    if n < 3:
        raise InputError("method comparison needs at least 3 paired results")

    findings: list[str] = []

    unit = "%" if args.relative else "units"
    try:
        ba = bland_altman(ref, test, relative=args.relative)
        diffs = [t - r for r, t in zip(ref, test)]
        if args.relative:
            diffs = [100.0 * d / (0.5 * (r + t)) for d, r, t in zip(diffs, ref, test)]
        tost = tost_paired(diffs, args.margin, args.alpha)
        # The paired t test is shown only for contrast; TOST checked for positive SD.
        sd = ba["sd_differences"]
        t_stat = ba["bias"] / (sd / math.sqrt(n))
        p_naive = 2.0 * t_cdf(-abs(t_stat), n - 1)
        ols = fit_linear(ref, test)
        if not math.isfinite(ols.slope):
            raise InputError("non-finite regression; check measurement scale")
        dem = deming(ref, test, args.lambda_ratio)
    except (ArithmeticError, ValueError) as exc:
        raise InputError("measurements outside numerical range; check units and scale") from exc
    try:
        pb = passing_bablok(ref, test)
    except InputError as exc:
        pb = None
        note(f"Passing-Bablok not computed: {exc}")

    lo, hi = dem["slope_ci95"]
    if lo is None or hi is None or not (math.isfinite(lo) and math.isfinite(hi)):
        slope_interval = "unavailable"
        message = "Deming slope 95% CI unavailable: incomplete or non-finite jackknife"
        if args.slope_tolerance is None:
            note(message)
        else:
            findings.append(message + "; slope tolerance not demonstrated")
    else:
        slope_interval = f"{lo:.6g} to {hi:.6g}"
        if args.slope_tolerance is not None:
            lower, upper = 1.0 - args.slope_tolerance, 1.0 + args.slope_tolerance
            if not lower <= lo <= hi <= upper:
                findings.append(
                    f"Deming slope 95% CI ({lo:.4g}, {hi:.4g}) is not contained in "
                    f"[{lower:g}, {upper:g}]"
                )

    # Preserve the original machine-readable summary key for TSV/JSON consumers.
    ols_label = "OLS slope (for contrast)" if args.format == "table" else "OLS slope (biased here)"
    ci_label = f"{100 * (1 - 2 * args.alpha):g}% CI"
    summary = [
        {"statistic": "n pairs", "value": n},
        {"statistic": f"mean difference ({unit})", "value": ba["bias"]},
        {"statistic": "difference 95% CI", "value":
            f"{ba['bias_ci95'][0]:.6g} to {ba['bias_ci95'][1]:.6g}"},
        {"statistic": f"SD of differences ({unit})", "value": sd},
        {"statistic": "limits of agreement", "value":
            f"{ba['loa_lower']:.6g} to {ba['loa_upper']:.6g}"},
        {"statistic": "LoA 95% CI half-width", "value": ba["loa_ci95_halfwidth"]},
        {"statistic": "--- equivalence ---", "value": ""},
        {"statistic": "TOST margin", "value": args.margin},
        {"statistic": "TOST p-value", "value": tost["p_value"]},
        {"statistic": f"{ci_label} (TOST)", "value":
            f"{tost['ci_1_minus_2alpha'][0]:.6g} to {tost['ci_1_minus_2alpha'][1]:.6g}"},
        {"statistic": "equivalent at stated margin", "value": tost["equivalent"]},
        {"statistic": "--- for contrast only ---", "value": ""},
        {"statistic": "paired t-test p (NOT equivalence)", "value": p_naive},
        {"statistic": "--- regressions ---", "value": ""},
        {"statistic": ols_label, "value": ols.slope},
        {"statistic": "Deming slope", "value": dem["slope"]},
        {"statistic": "Deming slope 95% CI", "value": slope_interval},
        {"statistic": "Deming intercept", "value": dem["intercept"]},
    ]
    if pb:
        summary += [
            {"statistic": "Passing-Bablok slope", "value": pb["slope"]},
            {"statistic": "Passing-Bablok slope 95% CI", "value":
                f"{pb['slope_ci95'][0]:.6g} to {pb['slope_ci95'][1]:.6g}"},
            {"statistic": "Passing-Bablok intercept", "value": pb["intercept"]},
        ]

    prop = ba.get("proportional_bias")
    if prop and prop["p_value"] is None and prop["slope"] != 0:
        findings.append("difference trends exactly with pair mean; trend p-value unavailable")
    elif prop and prop["p_value"] is not None:
        summary.append(
            {"statistic": "proportional bias p (difference vs mean)", "value": prop["p_value"]}
        )
        if prop["p_value"] < 0.05:
            findings.append(
                f"the difference trends with concentration (slope {prop['slope']:.4g}, "
                f"p={prop['p_value']:.4g}): a single mean bias does not describe the "
                "disagreement, and limits of agreement are misleading"
            )

    if not tost["equivalent"]:
        findings.append(
            f"equivalence NOT demonstrated at +/-{args.margin:g} {unit}: the "
            f"{ci_label} "
            f"({tost['ci_1_minus_2alpha'][0]:.4g}, {tost['ci_1_minus_2alpha'][1]:.4g}) is not "
            f"contained in the margin"
        )

    if args.format == "json":
        emit([{"summary": {r["statistic"]: r["value"] for r in summary
                           if not r["statistic"].startswith("---")},
               "bland_altman": ba, "deming": dem,
               "passing_bablok": pb, "tost": tost,
               "ols_slope": ols.slope, "paired_t_p_value": p_naive,
               "findings": findings}], "json")
    else:
        emit(summary, args.format)

    if math.isfinite(p_naive) and p_naive > 0.05 and not tost["equivalent"]:
        note(
            f"the paired t-test gives p={p_naive:.4g}, which would often be written up as "
            "'no significant difference'. TOST shows equivalence is NOT established at the "
            "stated margin. Absence of a detected difference is not evidence of equivalence"
        )
    note(
        "OLS treats reference values as fixed; independent reference error can attenuate the "
        "slope. Choose the regression and Deming error ratio from the measurement model"
    )
    note(
        "TOST concerns mean paired bias only. Pre-state its margin and separate individual "
        "agreement limits; mean equivalence does not establish interchangeability"
    )
    for f in findings:
        finding(f)
    if not findings:
        note("no findings against the checks that were run")
    note("this tool does not decide that a transfer or comparison passes")
    return EXIT_FINDINGS if findings else EXIT_OK


if __name__ == "__main__":
    run_cli(main)
