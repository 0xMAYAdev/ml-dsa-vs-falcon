"""Advanced performance measurements across message sizes.

This module times signing and verification for 32-byte, 1 KiB, and 1 MiB
messages. Key generation is timed once per scheme because it does not
depend on the message. Existing ``benchmark.py`` behaviour is unchanged.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Callable

import oqs

from pqsig.machine import collect_machine_metadata
from pqsig.schemes import SCHEMES, require_mechanisms
from pqsig.stats import summarize_timings

MESSAGE_SIZES: dict[str, int] = {
    "small": 32,
    "medium": 1024,
    "large": 1024 * 1024,
}


def _time_ms(fn: Callable[[], object]) -> float:
    start = time.perf_counter()
    fn()
    return (time.perf_counter() - start) * 1000.0


def _message(size: int) -> bytes:
    return bytes((index % 256) for index in range(size))


def measure_scheme(
    name: str,
    *,
    keygen_iters: int,
    sign_iters: int,
    verify_iters: int,
    warmup: int,
    message_sizes: dict[str, int] | None = None,
) -> dict[str, object]:
    sizes = message_sizes or MESSAGE_SIZES
    keygen_times: list[float] = []
    by_size: dict[str, object] = {}

    with oqs.Signature(name) as signer, oqs.Signature(name) as verifier:
        warmup_message = _message(32)
        for _ in range(warmup):
            public_key = signer.generate_keypair()
            signature = signer.sign(warmup_message)
            if not verifier.verify(warmup_message, signature, public_key):
                raise RuntimeError(f"{name}: warmup verification failed")

        public_key = b""
        for _ in range(keygen_iters):
            holder: dict[str, bytes] = {}

            def _keygen() -> None:
                holder["pk"] = signer.generate_keypair()

            keygen_times.append(_time_ms(_keygen))
            public_key = holder["pk"]

        for label, size in sizes.items():
            message = _message(size)
            signature = signer.sign(message)
            if not verifier.verify(message, signature, public_key):
                raise RuntimeError(f"{name}: setup verification failed for {label}")

            sign_times: list[float] = []
            last_sig = signature
            for _ in range(sign_iters):
                holder_sig: dict[str, bytes] = {}

                def _sign() -> None:
                    holder_sig["sig"] = signer.sign(message)

                sign_times.append(_time_ms(_sign))
                last_sig = holder_sig["sig"]
                if not verifier.verify(message, last_sig, public_key):
                    raise RuntimeError(f"{name}: signature failed to verify for {label}")

            verify_times: list[float] = []
            for _ in range(verify_iters):
                ok_holder = {"ok": False}

                def _verify() -> None:
                    ok_holder["ok"] = verifier.verify(message, last_sig, public_key)

                verify_times.append(_time_ms(_verify))
                if not ok_holder["ok"]:
                    raise RuntimeError(f"{name}: verification failed for {label}")

            by_size[label] = {
                "message_bytes": size,
                "signature_bytes": len(last_sig),
                "sign": summarize_timings(sign_times),
                "verify": summarize_timings(verify_times),
            }

    return {
        "scheme": name,
        "keygen": summarize_timings(keygen_times),
        "messages": by_size,
    }


def run_advanced_perf(
    *,
    keygen_iters: int = 40,
    sign_iters: int = 40,
    verify_iters: int = 40,
    warmup: int = 3,
    message_sizes: dict[str, int] | None = None,
) -> dict[str, object]:
    require_mechanisms()
    sizes = message_sizes or MESSAGE_SIZES
    results = [
        measure_scheme(
            name,
            keygen_iters=keygen_iters,
            sign_iters=sign_iters,
            verify_iters=verify_iters,
            warmup=warmup,
            message_sizes=sizes,
        )
        for name in SCHEMES
    ]
    meta = collect_machine_metadata()
    meta.update(
        {
            "benchmark": "pqsig.advanced_perf",
            "keygen_iters": keygen_iters,
            "sign_iters": sign_iters,
            "verify_iters": verify_iters,
            "warmup": warmup,
            "message_sizes": sizes,
            "percentile_method": "nearest-rank",
            "schemes": list(SCHEMES),
            "measurement_conditions": [
                "single process on a shared cloud VM",
                "no CPU pinning and no isolated core",
                "timings use time.perf_counter",
                "mean, stdev, median, and nearest-rank p50/p95/p99 are reported",
            ],
        }
    )
    return {"meta": meta, "results": results}


def _print_report(payload: dict[str, object]) -> None:
    meta = payload["meta"]
    assert isinstance(meta, dict)
    print("ML-DSA vs Falcon advanced performance")
    print(
        f"CPU {meta['cpu_model']}  |  logical CPUs {meta['cpu_count_logical']}  |  "
        f"Python {meta['python']}  |  liboqs {meta['liboqs']}"
    )
    print(f"platform: {meta['platform']}")
    print(
        "iterations: "
        f"warmup={meta['warmup']}  keygen={meta['keygen_iters']}  "
        f"sign={meta['sign_iters']}  verify={meta['verify_iters']}"
    )
    print()
    print(
        f"{'scheme':<12} {'msg':<7} {'op':<7} {'mean':>8} {'stdev':>8} "
        f"{'median':>8} {'p95':>8} {'p99':>8} {'ops/s med':>10}"
    )
    for row in payload["results"]:  # type: ignore[union-attr]
        keygen = row["keygen"]
        print(
            f"{row['scheme']:<12} {'n/a':<7} {'keygen':<7} "
            f"{keygen['mean_ms']:8.3f} {keygen['stdev_ms']:8.3f} "
            f"{keygen['median_ms']:8.3f} {keygen['p95_ms']:8.3f} "
            f"{keygen['p99_ms']:8.3f} {keygen['throughput_ops_per_sec_from_median']:10.1f}"
        )
        for label, block in row["messages"].items():
            for op in ("sign", "verify"):
                stats = block[op]
                print(
                    f"{row['scheme']:<12} {label:<7} {op:<7} "
                    f"{stats['mean_ms']:8.3f} {stats['stdev_ms']:8.3f} "
                    f"{stats['median_ms']:8.3f} {stats['p95_ms']:8.3f} "
                    f"{stats['p99_ms']:8.3f} {stats['throughput_ops_per_sec_from_median']:10.1f}"
                )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keygen-iters", type=int, default=40)
    parser.add_argument("--sign-iters", type=int, default=40)
    parser.add_argument("--verify-iters", type=int, default=40)
    parser.add_argument("--warmup", type=int, default=3)
    parser.add_argument("--json-out", type=Path, default=None)
    parser.add_argument(
        "--skip-large",
        action="store_true",
        help="omit the 1 MiB message size",
    )
    args = parser.parse_args(argv)

    sizes = dict(MESSAGE_SIZES)
    if args.skip_large:
        sizes.pop("large")

    payload = run_advanced_perf(
        keygen_iters=args.keygen_iters,
        sign_iters=args.sign_iters,
        verify_iters=args.verify_iters,
        warmup=args.warmup,
        message_sizes=sizes,
    )
    _print_report(payload)
    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {args.json_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
