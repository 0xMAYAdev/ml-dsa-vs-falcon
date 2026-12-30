"""Student-t interval checks."""

from __future__ import annotations

import math

from pqsig.stats import mean_ci95, student_t_crit_975, summarize_timings


def test_student_t_critical_value_for_four_degrees() -> None:
    assert student_t_crit_975(4) == 2.7764451052


def test_mean_ci95_matches_the_student_t_formula() -> None:
    samples = [1.0, 2.0, 3.0, 4.0, 5.0]
    low, high = mean_ci95(samples)
    mean = 3.0
    stdev = math.sqrt(2.5)
    half = 2.7764451052 * stdev / math.sqrt(5)
    assert math.isclose(low, mean - half)
    assert math.isclose(high, mean + half)


def test_summarize_timings_includes_the_interval() -> None:
    summary = summarize_timings([1.0, 2.0, 3.0])
    assert summary["ci95_low_ms"] < summary["mean_ms"] < summary["ci95_high_ms"]
