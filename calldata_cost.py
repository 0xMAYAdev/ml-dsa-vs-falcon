#!/usr/bin/env python3
"""Compute EIP-2028 calldata gas for real ML-DSA and Falcon byte arrays.

The calculator generates a fresh keypair and signature for each scheme,
counts zero and non-zero bytes, and prices those bytes at 4 gas (zero) and
16 gas (non-zero). Falcon signatures are variable-length, so the script
repeats signing and reports min/max/mean/median over the samples.

This is calldata cost only. It is not a measurement of EVM verification gas.
"""

from __future__ import annotations

import argparse
import json
import platform
import statistics
import sys
from pathlib import Path

import oqs

from pqsig.calldata import describe_bytes
from pqsig.schemes import SCHEMES, get_scheme_info, require_mechanisms

MESSAGE = b"ml-dsa-vs-falcon calldata message"


def measure_scheme(name: str, samples: int) -> dict[str, object]:
    info = get_scheme_info(name)
    signature_rows: list[dict[str, int]] = []
    public_key_row: dict[str, int] | None = None
    combined_rows: list[dict[str, int]] = []

    with oqs.Signature(name) as signer:
        public_key = signer.generate_keypair()
        public_key_row = describe_bytes(public_key)
        if len(public_key) != info.public_key_bytes:
            raise RuntimeError(f"{name}: unexpected public key length")

        for _ in range(samples):
            signature = signer.sign(MESSAGE)
            if not (0 < len(signature) <= info.max_signature_bytes):
                raise RuntimeError(f"{name}: unexpected signature length")
            signature_rows.append(describe_bytes(signature))
            combined_rows.append(describe_bytes(public_key + signature))

    def _series(rows: list[dict[str, int]], field: str) -> dict[str, float]:
        values = [row[field] for row in rows]
        return {
            "min": min(values),
            "max": max(values),
            "mean": statistics.fmean(values),
            "median": statistics.median(values),
        }

    assert public_key_row is not None
    return {
        "scheme": name,
        "samples": samples,
        "public_key": public_key_row,
        "signature_length_bytes": _series(signature_rows, "length_bytes"),
        "signature_zero_bytes": _series(signature_rows, "zero_bytes"),
        "signature_nonzero_bytes": _series(signature_rows, "nonzero_bytes"),
        "signature_eip2028_calldata_gas": _series(
            signature_rows, "eip2028_calldata_gas"
        ),
        "signature_eip7623_floor_gas": _series(signature_rows, "eip7623_floor_gas"),
        "signature_eip7976_floor_gas": _series(signature_rows, "eip7976_floor_gas"),
        "public_key_plus_signature_eip2028_calldata_gas": _series(
            combined_rows, "eip2028_calldata_gas"
        ),
        "public_key_plus_signature_eip7623_floor_gas": _series(
            combined_rows, "eip7623_floor_gas"
        ),
        "public_key_plus_signature_eip7976_floor_gas": _series(
            combined_rows, "eip7976_floor_gas"
        ),
        "example_signature": signature_rows[0],
        "example_public_key_plus_signature": combined_rows[0],
    }


def print_report(results: list[dict[str, object]], meta: dict[str, object]) -> None:
    print("ML-DSA vs Falcon EIP-2028 calldata cost")
    print(
        f"liboqs-python {meta['liboqs_python']}  |  liboqs {meta['liboqs']}  |  "
        f"Python {meta['python']}"
    )
    print(f"platform: {meta['platform']}")
    print(f"samples per scheme: {meta['samples']}")
    print("pricing:")
    print("  EIP-2028: 4 gas per zero byte, 16 gas per non-zero byte")
    print("  EIP-7623 floor: 10 gas per zero byte, 40 gas per non-zero byte")
    print("  EIP-7976 floor: 64 gas per byte; scheduled for mainnet, not live there yet")
    print("excludes: 21000 tx base cost and ABI encoding")
    print()
    print(
        f"{'scheme':<12} {'pk B':>6} {'pk 4/16':>8} {'pk 10/40':>9} {'pk 64':>8} "
        f"{'sig B med':>9} {'sig 4/16':>9} {'sig 10/40':>10} {'sig 64':>8}"
    )
    for row in results:
        pk = row["public_key"]
        sig_len = row["signature_length_bytes"]
        sig_2028 = row["signature_eip2028_calldata_gas"]
        sig_7623 = row["signature_eip7623_floor_gas"]
        sig_7976 = row["signature_eip7976_floor_gas"]
        assert isinstance(pk, dict)
        assert isinstance(sig_len, dict)
        assert isinstance(sig_2028, dict)
        assert isinstance(sig_7623, dict)
        assert isinstance(sig_7976, dict)
        print(
            f"{row['scheme']:<12} {pk['length_bytes']:>6} "
            f"{pk['eip2028_calldata_gas']:>8} "
            f"{pk['eip7623_floor_gas']:>9} "
            f"{pk['eip7976_floor_gas']:>8} "
            f"{sig_len['median']:>9.1f} "
            f"{sig_2028['median']:>9.1f} "
            f"{sig_7623['median']:>10.1f} "
            f"{sig_7976['median']:>8.1f}"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=40)
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    require_mechanisms()
    meta = {
        "liboqs_python": oqs.oqs_python_version(),
        "liboqs": oqs.oqs_version(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "samples": args.samples,
        "message_bytes": len(MESSAGE),
        "zero_byte_gas": 4,
        "nonzero_byte_gas": 16,
        "eip": "EIP-2028",
    }
    results = [measure_scheme(name, args.samples) for name in SCHEMES]
    print_report(results, meta)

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
