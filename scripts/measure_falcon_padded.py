#!/usr/bin/env python3
"""Measure liboqs Falcon-padded-512 and Falcon-padded-1024 separately.

These identifiers are not part of the default five-scheme comparison.
They emit fixed-length padded signatures: 666 bytes for Falcon-padded-512
and 1280 bytes for Falcon-padded-1024. The original unpadded tables stay
the comparison baseline.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import oqs

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benchmark import MESSAGE, bench_scheme  # noqa: E402
from pqsig.schemes import get_scheme_info, require_mechanisms  # noqa: E402

PADDED_SCHEMES = ("Falcon-padded-512", "Falcon-padded-1024")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keygen-iters", type=int, default=40)
    parser.add_argument("--sign-iters", type=int, default=40)
    parser.add_argument("--verify-iters", type=int, default=40)
    parser.add_argument("--warmup", type=int, default=3)
    parser.add_argument("--json-out", type=Path, default=ROOT / "results" / "falcon_padded.json")
    args = parser.parse_args()

    require_mechanisms(PADDED_SCHEMES)
    results = []
    for name in PADDED_SCHEMES:
        info = get_scheme_info(name)
        row = bench_scheme(
            name,
            keygen_iters=args.keygen_iters,
            sign_iters=args.sign_iters,
            verify_iters=args.verify_iters,
            warmup=args.warmup,
        )
        expected = 666 if name.endswith("512") else 1280
        if row["measured_signature_bytes_min"] != expected or row["measured_signature_bytes_max"] != expected:
            raise RuntimeError(f"{name}: expected fixed signature length {expected}")
        row["encoding"] = "liboqs padded Falcon signature"
        row["compared_with"] = "Falcon-512" if name.endswith("512") else "Falcon-1024"
        row["library_public_key_bytes"] = info.public_key_bytes
        results.append(row)
        print(
            f"{name}: pk {row['measured_public_key_bytes']} "
            f"sig {row['measured_signature_bytes_median']} "
            f"verify median {row['verify']['median_ms']:.3f} ms"
        )

    payload = {
        "meta": {
            "schemes": list(PADDED_SCHEMES),
            "note": (
                "Labelled separately from the default unpadded Falcon-512 and "
                "Falcon-1024 identifiers. Not mixed into the original tables."
            ),
            "liboqs": oqs.oqs_version(),
            "message_bytes": len(MESSAGE),
            "iterations": {
                "warmup": args.warmup,
                "keygen": args.keygen_iters,
                "sign": args.sign_iters,
                "verify": args.verify_iters,
            },
        },
        "results": results,
    }
    args.json_out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {args.json_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
