#!/usr/bin/env python3
"""Run the existing benchmark in independent processes and aggregate them.

Each run is a fresh ``benchmark.py`` process. Raw per-run JSON is kept.
The aggregate reports the mean and sample standard deviation of the
per-run medians, plus a two-sided 95% Student-t interval for that mean.
The original ``results/benchmark.json`` single-run dump is left unchanged
unless ``--replace-single-run`` is passed.
"""

from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pqsig.stats import mean_ci95  # noqa: E402

OPERATIONS = ("keygen", "sign", "verify")


def _run_once(args: argparse.Namespace, out: Path) -> dict[str, object]:
    command = [
        sys.executable,
        str(ROOT / "benchmark.py"),
        "--keygen-iters",
        str(args.keygen_iters),
        "--sign-iters",
        str(args.sign_iters),
        "--verify-iters",
        str(args.verify_iters),
        "--warmup",
        str(args.warmup),
        "--json-out",
        str(out),
    ]
    subprocess.run(command, cwd=ROOT, check=True)
    return json.loads(out.read_text(encoding="utf-8"))


def _series(values: list[float]) -> dict[str, float]:
    low, high = mean_ci95(values)
    return {
        "n": float(len(values)),
        "mean": statistics.fmean(values),
        "stdev": statistics.stdev(values) if len(values) > 1 else 0.0,
        "median": statistics.median(values),
        "min": min(values),
        "max": max(values),
        "ci95_low": low,
        "ci95_high": high,
        "relative_stdev": (
            statistics.stdev(values) / statistics.fmean(values)
            if len(values) > 1 and statistics.fmean(values) != 0
            else 0.0
        ),
    }


def aggregate(runs: list[dict[str, object]]) -> dict[str, object]:
    schemes = [row["scheme"] for row in runs[0]["results"]]  # type: ignore[index]
    aggregated = []
    for scheme in schemes:
        block: dict[str, object] = {"scheme": scheme}
        for operation in OPERATIONS:
            medians = []
            means = []
            for run in runs:
                row = next(item for item in run["results"] if item["scheme"] == scheme)  # type: ignore[index]
                medians.append(float(row[operation]["median_ms"]))
                means.append(float(row[operation]["mean_ms"]))
            block[operation] = {
                "median_ms_across_runs": _series(medians),
                "mean_ms_across_runs": _series(means),
                "per_run_median_ms": medians,
                "per_run_mean_ms": means,
            }
        aggregated.append(block)
    return {
        "meta": {
            "runs": len(runs),
            "process_model": "one independent benchmark.py process per run",
            "ci_method": "two-sided 95% Student-t interval for the mean of per-run medians",
            "source_runs": [f"results/multirun/run_{index:02d}.json" for index in range(1, len(runs) + 1)],
        },
        "results": aggregated,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--keygen-iters", type=int, default=300)
    parser.add_argument("--sign-iters", type=int, default=500)
    parser.add_argument("--verify-iters", type=int, default=500)
    parser.add_argument("--warmup", type=int, default=10)
    parser.add_argument("--out-dir", type=Path, default=ROOT / "results" / "multirun")
    parser.add_argument("--json-out", type=Path, default=ROOT / "results" / "benchmark_multirun.json")
    args = parser.parse_args()
    if args.runs < 2:
        raise SystemExit("--runs must be at least 2")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    runs = []
    for index in range(1, args.runs + 1):
        out = args.out_dir / f"run_{index:02d}.json"
        print(f"starting independent run {index}/{args.runs}", flush=True)
        runs.append(_run_once(args, out))

    payload = aggregate(runs)
    args.json_out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {args.json_out}")
    for row in payload["results"]:
        for operation in OPERATIONS:
            series = row[operation]["median_ms_across_runs"]
            print(
                f"{row['scheme']} {operation}: median-of-runs "
                f"{series['mean']:.3f} ± {series['stdev']:.3f} ms "
                f"(95% CI {series['ci95_low']:.3f}–{series['ci95_high']:.3f})"
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
