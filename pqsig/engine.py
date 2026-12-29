"""Reusable benchmark engine for ML-DSA and Falcon measurements.

The engine calls the existing measurement functions. It does not replace
``benchmark.py`` or ``memory.py``; those scripts remain the detailed
command-line entry points. This module is the single place that runs both
and writes one combined result.
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
from pathlib import Path

import oqs

from pqsig.schemes import SCHEMES, require_mechanisms


def measure_timing(
    *,
    keygen_iters: int,
    sign_iters: int,
    verify_iters: int,
    warmup: int,
) -> list[dict[str, object]]:
    import benchmark

    return [
        benchmark.bench_scheme(
            name,
            keygen_iters=keygen_iters,
            sign_iters=sign_iters,
            verify_iters=verify_iters,
            warmup=warmup,
        )
        for name in SCHEMES
    ]


def measure_memory(*, trials: int) -> list[dict[str, object]]:
    import memory

    results: list[dict[str, object]] = []
    baseline_for = {
        "keygen": "baseline",
        "sign": "baseline-sign",
        "verify": "baseline-verify",
    }
    for scheme in SCHEMES:
        for operation in ("keygen", "sign", "verify"):
            baselines = [memory._run_child(scheme, baseline_for[operation]) for _ in range(trials)]
            trials_out = [memory._run_child(scheme, operation) for _ in range(trials)]
            base_peaks = [int(row["ru_maxrss_bytes"]) for row in baselines]
            op_peaks = [int(row["ru_maxrss_bytes"]) for row in trials_out]
            deltas = [op - base for op, base in zip(op_peaks, base_peaks)]
            tm_peaks = [int(row["tracemalloc_peak_bytes"]) for row in trials_out]
            results.append(
                {
                    "scheme": scheme,
                    "operation": operation,
                    "baseline_ru_maxrss_bytes_median": memory._median(base_peaks),
                    "operation_ru_maxrss_bytes_median": memory._median(op_peaks),
                    "ru_maxrss_delta_bytes_median": memory._median(deltas),
                    "tracemalloc_peak_bytes_median": memory._median(tm_peaks),
                }
            )
    return results


def run_engine(
    *,
    keygen_iters: int = 300,
    sign_iters: int = 500,
    verify_iters: int = 500,
    warmup: int = 10,
    memory_trials: int = 7,
    include_memory: bool = True,
) -> dict[str, object]:
    require_mechanisms()
    timing = measure_timing(
        keygen_iters=keygen_iters,
        sign_iters=sign_iters,
        verify_iters=verify_iters,
        warmup=warmup,
    )
    memory_results = measure_memory(trials=memory_trials) if include_memory else []
    return {
        "meta": {
            "engine": "pqsig.engine",
            "liboqs_python": oqs.oqs_python_version(),
            "liboqs": oqs.oqs_version(),
            "python": platform.python_version(),
            "platform": platform.platform(),
            "keygen_iters": keygen_iters,
            "sign_iters": sign_iters,
            "verify_iters": verify_iters,
            "warmup": warmup,
            "memory_trials": memory_trials if include_memory else 0,
            "schemes": list(SCHEMES),
        },
        "timing": timing,
        "memory": memory_results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keygen-iters", type=int, default=300)
    parser.add_argument("--sign-iters", type=int, default=500)
    parser.add_argument("--verify-iters", type=int, default=500)
    parser.add_argument("--warmup", type=int, default=10)
    parser.add_argument("--memory-trials", type=int, default=7)
    parser.add_argument("--skip-memory", action="store_true")
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args(argv)

    payload = run_engine(
        keygen_iters=args.keygen_iters,
        sign_iters=args.sign_iters,
        verify_iters=args.verify_iters,
        warmup=args.warmup,
        memory_trials=args.memory_trials,
        include_memory=not args.skip_memory,
    )
    print("pqsig benchmark engine")
    print(
        f"liboqs {payload['meta']['liboqs']}  |  "  # type: ignore[index]
        f"iterations keygen={args.keygen_iters} sign={args.sign_iters} verify={args.verify_iters}"
    )
    for row in payload["timing"]:  # type: ignore[union-attr]
        verify = row["verify"]
        print(
            f"{row['scheme']:<12} pk={row['measured_public_key_bytes']} "
            f"sig_med={row['measured_signature_bytes_median']} "
            f"verify_median_ms={verify['median_ms']:.3f} "
            f"verify_ops_s={verify['throughput_ops_per_sec_from_median']:.1f}"
        )
    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {args.json_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
