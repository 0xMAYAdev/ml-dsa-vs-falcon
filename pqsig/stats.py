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


def summarize_timings(samples_ms: list[float]) -> dict[str, float]:
    if not samples_ms:
        raise ValueError("timing summary requires at least one sample")
    mean_ms = statistics.fmean(samples_ms)
    median_ms = statistics.median(samples_ms)
    return {
        "mean_ms": mean_ms,
        "median_ms": median_ms,
        "p50_ms": percentile_nearest_rank(samples_ms, 50.0),
        "p95_ms": percentile_nearest_rank(samples_ms, 95.0),
        "p99_ms": percentile_nearest_rank(samples_ms, 99.0),
        "min_ms": min(samples_ms),
        "max_ms": max(samples_ms),
        "stdev_ms": statistics.stdev(samples_ms) if len(samples_ms) > 1 else 0.0,
        "throughput_ops_per_sec_from_mean": (1000.0 / mean_ms) if mean_ms > 0 else 0.0,
        "throughput_ops_per_sec_from_median": (1000.0 / median_ms) if median_ms > 0 else 0.0,
    }
