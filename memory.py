#!/usr/bin/env python3
"""Measure peak memory for ML-DSA and Falcon keygen, sign, and verify.

Each trial is a fresh subprocess. Two subprocess kinds are used:

* baseline: import liboqs and construct the Signature objects, then stop.
* operation: do the same setup, then perform the operation once.

The reported RSS delta is the operation process peak minus the baseline
process peak, using resource.getrusage(ru_maxrss). A zero or negative delta
means the operation did not raise the process high-water mark above the
cost of importing liboqs, at the resolution of ru_maxrss. It does not mean
the operation allocates nothing.

tracemalloc is recorded only for the Python heap. Native liboqs allocations
are visible to ru_maxrss only when they increase the process peak.
"""

from __future__ import annotations

import argparse
import gc
import json
import platform
import resource
import statistics
import subprocess
import sys
import tracemalloc
from pathlib import Path

MESSAGE = b"ml-dsa-vs-falcon memory message"


def _ru_maxrss_bytes() -> int:
    usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # Linux reports kilobytes; macOS reports bytes.
    if sys.platform == "darwin":
        return int(usage)
    return int(usage) * 1024


def _vmhwm_kb() -> int | None:
    status = Path("/proc/self/status")
    if not status.exists():
        return None
    for line in status.read_text(encoding="utf-8").splitlines():
        if line.startswith("VmHWM:"):
            return int(line.split()[1])
    return None


def _child(scheme: str, operation: str) -> dict[str, object]:
    import oqs

    with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
        public_key = None
        signature = None
        # Setup that a later operation needs is done before the baseline
        # snapshot, so the delta is not charged for key generation.
        if operation in ("baseline-sign", "sign", "baseline-verify", "verify"):
            public_key = signer.generate_keypair()
        if operation in ("baseline-verify", "verify"):
            signature = signer.sign(MESSAGE)
            if not verifier.verify(MESSAGE, signature, public_key):
                raise RuntimeError(f"{scheme}: setup verification failed")

        gc.collect()
        if operation.startswith("baseline"):
            return {
                "scheme": scheme,
                "operation": operation,
                "ru_maxrss_bytes": _ru_maxrss_bytes(),
                "vmhwm_kb": _vmhwm_kb(),
                "tracemalloc_peak_bytes": 0,
            }

        tracemalloc.start()
        tracemalloc.reset_peak()
        if operation == "keygen":
            public_key = signer.generate_keypair()
        elif operation == "sign":
            signature = signer.sign(MESSAGE)
        elif operation == "verify":
            if not verifier.verify(MESSAGE, signature, public_key):
                raise RuntimeError(f"{scheme}: verification failed")
        else:
            raise ValueError(f"unknown operation: {operation}")
        _current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

    return {
        "scheme": scheme,
        "operation": operation,
        "ru_maxrss_bytes": _ru_maxrss_bytes(),
        "vmhwm_kb": _vmhwm_kb(),
        "tracemalloc_peak_bytes": peak,
    }


def _run_child(scheme: str, operation: str) -> dict[str, object]:
    proc = subprocess.run(
        [
            sys.executable,
            str(Path(__file__).resolve()),
            "--child",
            "--scheme",
            scheme,
            "--operation",
            operation,
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"memory child failed for {scheme} {operation}:\n{proc.stderr}")
    lines = [line for line in proc.stdout.splitlines() if line.strip()]
    return json.loads(lines[-1])


def _median(values: list[int]) -> float:
    return float(statistics.median(values))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--child", action="store_true")
    parser.add_argument("--scheme")
    parser.add_argument(
        "--operation",
        choices=("baseline", "baseline-sign", "baseline-verify", "keygen", "sign", "verify"),
    )
    parser.add_argument("--trials", type=int, default=7)
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    if args.child:
        if not args.scheme or not args.operation:
            raise SystemExit("--child requires --scheme and --operation")
        print(json.dumps(_child(args.scheme, args.operation)))
        return 0

    from pqsig.schemes import SCHEMES, require_mechanisms
    import oqs

    require_mechanisms()
    print("ML-DSA vs Falcon memory measurement")
    print(f"liboqs-python {oqs.oqs_python_version()}  |  liboqs {oqs.oqs_version()}")
    print(f"Python {platform.python_version()}  |  {platform.platform()}")
    print(f"trials={args.trials}  each trial is a fresh subprocess")
    print("keygen baseline = import liboqs and construct Signature objects")
    print("sign baseline = keygen baseline plus one keygen")
    print("verify baseline = sign baseline plus one sign")
    print("operation peak = ru_maxrss after one additional keygen, sign, or verify")
    print("delta = operation peak - matching baseline peak; zero means the peak did not rise")
    print()

    results: list[dict[str, object]] = []
    print(
        f"{'scheme':<12} {'op':<7} {'tm peak B':>10} "
        f"{'base RSS B':>12} {'op RSS B':>12} {'delta B':>10}"
    )

    for scheme in SCHEMES:
        baseline_for = {
            "keygen": "baseline",
            "sign": "baseline-sign",
            "verify": "baseline-verify",
        }
        for operation in ("keygen", "sign", "verify"):
            baselines = [_run_child(scheme, baseline_for[operation]) for _ in range(args.trials)]
            base_peaks = [int(row["ru_maxrss_bytes"]) for row in baselines]
            trials = [_run_child(scheme, operation) for _ in range(args.trials)]
            op_peaks = [int(row["ru_maxrss_bytes"]) for row in trials]
            deltas = [op - base for op, base in zip(op_peaks, base_peaks)]
            tm_peaks = [int(row["tracemalloc_peak_bytes"]) for row in trials]
            summary = {
                "scheme": scheme,
                "operation": operation,
                "baseline_ru_maxrss_bytes": base_peaks,
                "operation_ru_maxrss_bytes": op_peaks,
                "ru_maxrss_delta_bytes": deltas,
                "baseline_ru_maxrss_bytes_median": _median(base_peaks),
                "operation_ru_maxrss_bytes_median": _median(op_peaks),
                "ru_maxrss_delta_bytes_median": _median(deltas),
                "tracemalloc_peak_bytes_median": _median(tm_peaks),
                "tracemalloc_peak_bytes_min": min(tm_peaks),
                "tracemalloc_peak_bytes_max": max(tm_peaks),
            }
            results.append(summary)
            print(
                f"{scheme:<12} {operation:<7} "
                f"{summary['tracemalloc_peak_bytes_median']:>10.0f} "
                f"{summary['baseline_ru_maxrss_bytes_median']:>12.0f} "
                f"{summary['operation_ru_maxrss_bytes_median']:>12.0f} "
                f"{summary['ru_maxrss_delta_bytes_median']:>10.0f}"
            )

    meta = {
        "liboqs_python": oqs.oqs_python_version(),
        "liboqs": oqs.oqs_version(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "trials": args.trials,
        "notes": [
            "each baseline and operation trial runs in its own fresh subprocess",
            "ru_maxrss is the process peak resident set, including native liboqs allocations",
            "the keygen delta subtracts a process that only imported liboqs",
            "the sign delta subtracts a process that imported liboqs and generated a key",
            "the verify delta subtracts a process that imported liboqs, generated a key, and signed",
            "a zero delta means the operation did not raise peak RSS above that baseline",
            "tracemalloc peak is Python-heap only and misses native liboqs allocations",
            "this is not a native allocator profile; liboqs may reuse buffers already faulted in during import",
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
