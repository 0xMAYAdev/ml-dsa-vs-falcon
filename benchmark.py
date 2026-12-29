#!/usr/bin/env python3
"""Measure ML-DSA and Falcon sizes and timings with liboqs-python.

Every size and timing printed here is measured in this process. Shared-VM
noise can inflate the mean, so both mean and median are reported.
"""

from __future__ import annotations

import argparse
import json
import platform
import statistics
import sys
import time
from pathlib import Path
from typing import Callable

import oqs

from pqsig.schemes import SCHEMES, get_scheme_info, require_mechanisms

MESSAGE = b"ml-dsa-vs-falcon benchmark message"


def _time_ms(fn: Callable[[], object]) -> float:
    start = time.perf_counter()
    fn()
    return (time.perf_counter() - start) * 1000.0


def _summarize(samples: list[float]) -> dict[str, float]:
    return {
        "mean_ms": statistics.fmean(samples),
        "median_ms": statistics.median(samples),
        "min_ms": min(samples),
        "max_ms": max(samples),
        "stdev_ms": statistics.stdev(samples) if len(samples) > 1 else 0.0,
    }


def bench_scheme(
    name: str,
    *,
    keygen_iters: int,
    sign_iters: int,
    verify_iters: int,
    warmup: int,
) -> dict[str, object]:
    info = get_scheme_info(name)

    with oqs.Signature(name) as signer, oqs.Signature(name) as verifier:
        for _ in range(warmup):
            pk = signer.generate_keypair()
            sig = signer.sign(MESSAGE)
            if not verifier.verify(MESSAGE, sig, pk):
                raise RuntimeError(f"{name}: warmup verification failed")

        public_key_sizes: list[int] = []
        secret_key_sizes: list[int] = []
        keygen_times: list[float] = []
        last_pk = b""
        last_sk = b""

        for _ in range(keygen_iters):
            holder: dict[str, bytes] = {}

            def _keygen() -> None:
                holder["pk"] = signer.generate_keypair()
                holder["sk"] = signer.export_secret_key()

            keygen_times.append(_time_ms(_keygen))
            last_pk = holder["pk"]
            last_sk = holder["sk"]
            public_key_sizes.append(len(last_pk))
            secret_key_sizes.append(len(last_sk))

        signature_sizes: list[int] = []
        sign_times: list[float] = []
        last_sig = b""

        for _ in range(sign_iters):
            holder_sig: dict[str, bytes] = {}

            def _sign() -> None:
                holder_sig["sig"] = signer.sign(MESSAGE)

            sign_times.append(_time_ms(_sign))
            last_sig = holder_sig["sig"]
            signature_sizes.append(len(last_sig))
            if not verifier.verify(MESSAGE, last_sig, last_pk):
                raise RuntimeError(f"{name}: signature failed to verify during benchmark")

        verify_times: list[float] = []
        for _ in range(verify_iters):
            ok_holder = {"ok": False}

            def _verify() -> None:
                ok_holder["ok"] = verifier.verify(MESSAGE, last_sig, last_pk)

            verify_times.append(_time_ms(_verify))
            if not ok_holder["ok"]:
                raise RuntimeError(f"{name}: verification failed during benchmark")

    if len(set(public_key_sizes)) != 1 or len(set(secret_key_sizes)) != 1:
        raise RuntimeError(f"{name}: key sizes were not constant across iterations")

    return {
        "scheme": name,
        "claimed_nist_level": info.claimed_nist_level,
        "library_public_key_bytes": info.public_key_bytes,
        "library_secret_key_bytes": info.secret_key_bytes,
        "library_max_signature_bytes": info.max_signature_bytes,
        "measured_public_key_bytes": public_key_sizes[0],
        "measured_secret_key_bytes": secret_key_sizes[0],
        "measured_signature_bytes_min": min(signature_sizes),
        "measured_signature_bytes_max": max(signature_sizes),
        "measured_signature_bytes_mean": statistics.fmean(signature_sizes),
        "measured_signature_bytes_median": statistics.median(signature_sizes),
        "iterations": {
            "warmup": warmup,
            "keygen": keygen_iters,
            "sign": sign_iters,
            "verify": verify_iters,
        },
        "keygen": _summarize(keygen_times),
        "sign": _summarize(sign_times),
        "verify": _summarize(verify_times),
    }


def _fmt_ms(value: float) -> str:
    return f"{value:.3f}"


def print_report(results: list[dict[str, object]], meta: dict[str, object]) -> None:
    print("ML-DSA vs Falcon benchmark")
    print(
        f"liboqs-python {meta['liboqs_python']}  |  liboqs {meta['liboqs']}  |  "
        f"Python {meta['python']}"
    )
    print(f"platform: {meta['platform']}")
    print(
        "iterations: "
        f"warmup={meta['warmup']}  keygen={meta['keygen_iters']}  "
        f"sign={meta['sign_iters']}  verify={meta['verify_iters']}"
    )
    print(f"message length: {meta['message_bytes']} bytes")
    print()
    print(
        f"{'scheme':<12} {'lvl':>3} {'pk':>6} {'sk':>6} "
        f"{'sig min':>7} {'sig max':>7} {'sig mean':>8} {'sig med':>7}"
    )
    for row in results:
        print(
            f"{row['scheme']:<12} {row['claimed_nist_level']:>3} "
            f"{row['measured_public_key_bytes']:>6} "
            f"{row['measured_secret_key_bytes']:>6} "
            f"{row['measured_signature_bytes_min']:>7} "
            f"{row['measured_signature_bytes_max']:>7} "
            f"{row['measured_signature_bytes_mean']:>8.1f} "
            f"{row['measured_signature_bytes_median']:>7.1f}"
        )

    print()
    print("timings in milliseconds (mean / median)")
    print(
        f"{'scheme':<12} {'keygen mean':>12} {'keygen med':>11} "
        f"{'sign mean':>10} {'sign med':>9} {'verify mean':>12} {'verify med':>11}"
    )
    for row in results:
        keygen = row["keygen"]
        sign = row["sign"]
        verify = row["verify"]
        assert isinstance(keygen, dict)
        assert isinstance(sign, dict)
        assert isinstance(verify, dict)
        print(
            f"{row['scheme']:<12} "
            f"{_fmt_ms(float(keygen['mean_ms'])):>12} "
            f"{_fmt_ms(float(keygen['median_ms'])):>11} "
            f"{_fmt_ms(float(sign['mean_ms'])):>10} "
            f"{_fmt_ms(float(sign['median_ms'])):>9} "
            f"{_fmt_ms(float(verify['mean_ms'])):>12} "
            f"{_fmt_ms(float(verify['median_ms'])):>11}"
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keygen-iters", type=int, default=40)
    parser.add_argument("--sign-iters", type=int, default=80)
    parser.add_argument("--verify-iters", type=int, default=80)
    parser.add_argument("--warmup", type=int, default=3)
    parser.add_argument(
        "--json-out",
        type=Path,
        default=None,
        help="optional path to write the full measured results as JSON",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    require_mechanisms()

    meta = {
        "liboqs_python": oqs.oqs_python_version(),
        "liboqs": oqs.oqs_version(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "warmup": args.warmup,
        "keygen_iters": args.keygen_iters,
        "sign_iters": args.sign_iters,
        "verify_iters": args.verify_iters,
        "message_bytes": len(MESSAGE),
        "schemes": list(SCHEMES),
    }

    results = [
        bench_scheme(
            name,
            keygen_iters=args.keygen_iters,
            sign_iters=args.sign_iters,
            verify_iters=args.verify_iters,
            warmup=args.warmup,
        )
        for name in SCHEMES
    ]

    print_report(results, meta)

    if args.json_out is not None:
        payload = {"meta": meta, "results": results}
        args.json_out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print()
        print(f"wrote {args.json_out}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
