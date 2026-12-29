#!/usr/bin/env python3
"""Measure peak memory for ML-DSA and Falcon keygen, sign, and verify.

Two instruments are used, and they answer different questions:

* tracemalloc reports peak Python-heap allocations during the operation.
  It does not see allocations made inside native liboqs C code.
* Process RSS / high-water mark, read from /proc/self/status on Linux
  (VmRSS, VmHWM) and from resource.getrusage, includes native allocations
  but is process-wide and noisy.

Each scheme and operation runs in a fresh subprocess so the parent
interpreter's heap is not mixed into the child's RSS.
"""

from __future__ import annotations

import argparse
import gc
import json
import os
import platform
import resource
import statistics
import subprocess
import sys
import tracemalloc
from pathlib import Path

MESSAGE = b"ml-dsa-vs-falcon memory message"


def _read_proc_kb(field: str) -> int | None:
    status = Path("/proc/self/status")
    if not status.exists():
        return None
    prefix = f"{field}:"
    for line in status.read_text(encoding="utf-8").splitlines():
        if line.startswith(prefix):
            parts = line.split()
            return int(parts[1])
    return None


def _ru_maxrss_bytes() -> int:
    usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # Linux reports kilobytes; macOS reports bytes.
    if sys.platform == "darwin":
        return int(usage)
    return int(usage) * 1024


def _child(scheme: str, operation: str, repeats: int) -> dict[str, object]:
    import oqs

    with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
        public_key = signer.generate_keypair()
        signature = signer.sign(MESSAGE)
        if not verifier.verify(MESSAGE, signature, public_key):
            raise RuntimeError(f"{scheme}: warmup verification failed")

        # Baseline after import, context creation, and warmup so the delta
        # is attributable to the measured operation loop, not to loading liboqs.
        gc.collect()
        rss_before = _read_proc_kb("VmRSS")
        hwm_before = _read_proc_kb("VmHWM")
        ru_before = _ru_maxrss_bytes()

        tracemalloc.start()
        tracemalloc.reset_peak()

        for _ in range(repeats):
            if operation == "keygen":
                public_key = signer.generate_keypair()
            elif operation == "sign":
                signature = signer.sign(MESSAGE)
            elif operation == "verify":
                if not verifier.verify(MESSAGE, signature, public_key):
                    raise RuntimeError(f"{scheme}: verification failed")
            else:
                raise ValueError(f"unknown operation: {operation}")

        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        rss_after = _read_proc_kb("VmRSS")
        hwm_after = _read_proc_kb("VmHWM")
        ru_after = _ru_maxrss_bytes()

    return {
        "scheme": scheme,
        "operation": operation,
        "repeats": repeats,
        "tracemalloc_current_bytes": current,
        "tracemalloc_peak_bytes": peak,
        "vmrss_before_kb": rss_before,
        "vmrss_after_kb": rss_after,
        "vmrss_delta_kb": (
            None if rss_before is None or rss_after is None else rss_after - rss_before
        ),
        "vmhwm_before_kb": hwm_before,
        "vmhwm_after_kb": hwm_after,
        "vmhwm_delta_kb": (
            None if hwm_before is None or hwm_after is None else hwm_after - hwm_before
        ),
        "ru_maxrss_before_bytes": ru_before,
        "ru_maxrss_after_bytes": ru_after,
        "ru_maxrss_delta_bytes": ru_after - ru_before,
        "proc_available": rss_before is not None,
    }


def _run_child(scheme: str, operation: str, repeats: int) -> dict[str, object]:
    env = os.environ.copy()
    proc = subprocess.run(
        [
            sys.executable,
            str(Path(__file__).resolve()),
            "--child",
            "--scheme",
            scheme,
            "--operation",
            operation,
            "--repeats",
            str(repeats),
        ],
        check=False,
        capture_output=True,
        text=True,
        env=env,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"memory child failed for {scheme} {operation}:\n{proc.stderr}"
        )
    # liboqs-python logs to stdout on import; the JSON object is the last line.
    lines = [line for line in proc.stdout.splitlines() if line.strip()]
    return json.loads(lines[-1])


def _median_int(values: list[int]) -> float:
    return float(statistics.median(values))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--child", action="store_true")
    parser.add_argument("--scheme")
    parser.add_argument("--operation", choices=("keygen", "sign", "verify"))
    parser.add_argument("--repeats", type=int, default=20)
    parser.add_argument("--trials", type=int, default=5)
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    if args.child:
        if not args.scheme or not args.operation:
            raise SystemExit("--child requires --scheme and --operation")
        print(json.dumps(_child(args.scheme, args.operation, args.repeats)))
        return 0

    from pqsig.schemes import SCHEMES, require_mechanisms
    import oqs

    require_mechanisms()
    print("ML-DSA vs Falcon memory measurement")
    print(f"liboqs-python {oqs.oqs_python_version()}  |  liboqs {oqs.oqs_version()}")
    print(f"Python {platform.python_version()}  |  {platform.platform()}")
    print(
        f"trials={args.trials}  repeats_per_trial={args.repeats}  "
        "each trial is a fresh subprocess"
    )
    print(
        "tracemalloc = Python heap peak only; "
        "VmRSS/VmHWM/ru_maxrss = process-wide, includes native liboqs"
    )
    print()

    results: list[dict[str, object]] = []
    print(
        f"{'scheme':<12} {'op':<7} {'tm peak B':>10} "
        f"{'rss after KB':>13} {'hwm after KB':>13} "
        f"{'rss delta KB':>13} {'hwm delta KB':>13}"
    )

    for scheme in SCHEMES:
        for operation in ("keygen", "sign", "verify"):
            trials = [
                _run_child(scheme, operation, args.repeats) for _ in range(args.trials)
            ]
            tm_peaks = [int(row["tracemalloc_peak_bytes"]) for row in trials]
            rss_deltas = [
                int(row["vmrss_delta_kb"])
                for row in trials
                if row["vmrss_delta_kb"] is not None
            ]
            hwm_deltas = [
                int(row["vmhwm_delta_kb"])
                for row in trials
                if row["vmhwm_delta_kb"] is not None
            ]
            ru_deltas = [int(row["ru_maxrss_delta_bytes"]) for row in trials]
            summary = {
                "scheme": scheme,
                "operation": operation,
                "trials": trials,
                "tracemalloc_peak_bytes_median": _median_int(tm_peaks),
                "tracemalloc_peak_bytes_min": min(tm_peaks),
                "tracemalloc_peak_bytes_max": max(tm_peaks),
                "vmrss_delta_kb_median": _median_int(rss_deltas) if rss_deltas else None,
                "vmhwm_delta_kb_median": _median_int(hwm_deltas) if hwm_deltas else None,
                "ru_maxrss_delta_bytes_median": _median_int(ru_deltas),
                "vmrss_after_kb_median": _median_int(
                    [int(row["vmrss_after_kb"]) for row in trials if row["vmrss_after_kb"] is not None]
                )
                if any(row["vmrss_after_kb"] is not None for row in trials)
                else None,
                "vmhwm_after_kb_median": _median_int(
                    [int(row["vmhwm_after_kb"]) for row in trials if row["vmhwm_after_kb"] is not None]
                )
                if any(row["vmhwm_after_kb"] is not None for row in trials)
                else None,
                "ru_maxrss_after_bytes_median": _median_int(
                    [int(row["ru_maxrss_after_bytes"]) for row in trials]
                ),
            }
            results.append(summary)
            rss_after_txt = (
                f"{summary['vmrss_after_kb_median']:.1f}"
                if summary["vmrss_after_kb_median"] is not None
                else "n/a"
            )
            hwm_after_txt = (
                f"{summary['vmhwm_after_kb_median']:.1f}"
                if summary["vmhwm_after_kb_median"] is not None
                else "n/a"
            )
            rss_txt = (
                f"{summary['vmrss_delta_kb_median']:.1f}"
                if summary["vmrss_delta_kb_median"] is not None
                else "n/a"
            )
            hwm_txt = (
                f"{summary['vmhwm_delta_kb_median']:.1f}"
                if summary["vmhwm_delta_kb_median"] is not None
                else "n/a"
            )
            print(
                f"{scheme:<12} {operation:<7} "
                f"{summary['tracemalloc_peak_bytes_median']:>10.0f} "
                f"{rss_after_txt:>13} {hwm_after_txt:>13} "
                f"{rss_txt:>13} {hwm_txt:>13}"
            )

    meta = {
        "liboqs_python": oqs.oqs_python_version(),
        "liboqs": oqs.oqs_version(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "trials": args.trials,
        "repeats_per_trial": args.repeats,
        "notes": [
            "tracemalloc peak is Python-heap only and misses native liboqs allocations",
            "VmRSS, VmHWM, and ru_maxrss are process-wide and noisy",
            "each trial runs in a fresh subprocess after a warmup keygen/sign/verify",
            "reported summary values are medians across trials",
        ],
    }

    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(
            json.dumps({"meta": meta, "results": results}, indent=2) + "\n",
            encoding="utf-8",
        )
        print()
        print(f"wrote {args.json_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
