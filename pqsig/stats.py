"""Small statistics helpers used by the measurement scripts."""

from __future__ import annotations

import math
import statistics


def percentile_nearest_rank(samples: list[float], percentile: float) -> float:
    """Return the nearest-rank percentile of ``samples``.

    ``percentile`` is in ``[0, 100]``. Rank is ``ceil(p/100 * n)``, 1-based.
    """
    if not samples:
        raise ValueError("percentile requires at least one sample")
    if not 0.0 <= percentile <= 100.0:
        raise ValueError("percentile must be between 0 and 100")
    ordered = sorted(samples)
    if percentile == 0.0:
        return ordered[0]
    rank = math.ceil((percentile / 100.0) * len(ordered))
    return ordered[rank - 1]


# Two-sided 95% Student-t critical values for small degrees of freedom.
# For df > 30 the normal quantile 1.95996398454 is used.
_T_CRIT_975 = {
    1: 12.7062047364,
    2: 4.30265272991,
    3: 3.18244630528,
    4: 2.7764451052,
    5: 2.57058183661,
    6: 2.44691184879,
    7: 2.36462425101,
    8: 2.3060041352,
    9: 2.26215716274,
    10: 2.22813885196,
    11: 2.20098516008,
    12: 2.17881282966,
    13: 2.16036865646,
    14: 2.14478668792,
    15: 2.13144954556,
    16: 2.11990529922,
    17: 2.10981557783,
    18: 2.10092204024,
    19: 2.09302405441,
    20: 2.08596344727,
    21: 2.07961384473,
    22: 2.0738730679,
    23: 2.06865761042,
    24: 2.06389856163,
    25: 2.05953855275,
    26: 2.05552943864,
    27: 2.05183051648,
    28: 2.0484071418,
    29: 2.04522964213,
    30: 2.0422724563,
}


def student_t_crit_975(df: int) -> float:
    """Return the two-sided 95% Student-t critical value for ``df``."""
    if df < 1:
        raise ValueError("degrees of freedom must be at least 1")
    if df <= 30:
        return _T_CRIT_975[df]
    return 1.95996398454


def mean_ci95(samples: list[float]) -> tuple[float, float]:
    """Two-sided 95% confidence interval for the mean.

    Method: mean ± t_{0.975, n-1} * s / sqrt(n), with s the sample standard
    deviation. This interval describes the observed sample. It assumes the
    samples are independent. Timing samples from one process on a shared VM
    are not independent, so the interval is a descriptive summary of that
    run, not a portable population claim.
    """
    if len(samples) < 2:
        raise ValueError("a confidence interval requires at least two samples")
    mean = statistics.fmean(samples)
    half = student_t_crit_975(len(samples) - 1) * statistics.stdev(samples) / math.sqrt(len(samples))
    return mean - half, mean + half


def summarize_timings(samples_ms: list[float]) -> dict[str, float]:
    if not samples_ms:
        raise ValueError("timing summary requires at least one sample")
    mean_ms = statistics.fmean(samples_ms)
    median_ms = statistics.median(samples_ms)
    stdev_ms = statistics.stdev(samples_ms) if len(samples_ms) > 1 else 0.0
    if len(samples_ms) > 1:
        ci_low, ci_high = mean_ci95(samples_ms)
    else:
        ci_low, ci_high = mean_ms, mean_ms
    return {
        "n": float(len(samples_ms)),
        "mean_ms": mean_ms,
        "median_ms": median_ms,
        "p50_ms": percentile_nearest_rank(samples_ms, 50.0),
        "p95_ms": percentile_nearest_rank(samples_ms, 95.0),
        "p99_ms": percentile_nearest_rank(samples_ms, 99.0),
        "min_ms": min(samples_ms),
        "max_ms": max(samples_ms),
        "stdev_ms": stdev_ms,
        "ci95_low_ms": ci_low,
        "ci95_high_ms": ci_high,
        "throughput_ops_per_sec_from_mean": (1000.0 / mean_ms) if mean_ms > 0 else 0.0,
        "throughput_ops_per_sec_from_median": (1000.0 / median_ms) if median_ms > 0 else 0.0,
    }
