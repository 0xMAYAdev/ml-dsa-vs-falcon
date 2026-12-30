#!/usr/bin/env python3
"""Check Falcon round-3 KAT signatures with liboqs verify.

The submission KAT signed-message format is:

    signature length (2 bytes, big-endian)
    nonce (40 bytes)
    message
    signature

The reference ``crypto_sign`` writes a signature whose first byte is
``0x20 + logn`` (0x29 for Falcon-512, 0x2a for Falcon-1024). liboqs 0.17.0
detached signatures use ``0x30 + logn`` (0x39 and 0x3a). This script extracts
the KAT signature bytes and passes them to liboqs unchanged. It does not
rewrite the header or the compressed encoding.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import oqs

ROOT = Path(__file__).resolve().parents[1]
KAT_DIR = ROOT / "third_party" / "nist" / "falcon-round3"

CASES = (
    ("Falcon-512", "falcon512-KAT.rsp", 0x29, 0x39),
    ("Falcon-1024", "falcon1024-KAT.rsp", 0x2A, 0x3A),
)


def parse_rsp(path: Path) -> list[dict[str, str]]:
    records: list[dict[str, str]] = []
    current: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("count ="):
            if current:
                records.append(current)
            current = {}
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        current[key.strip()] = value.strip()
    if current:
        records.append(current)
    return records


def extract_signature(record: dict[str, str]) -> tuple[bytes, bytes, bytes]:
    message = bytes.fromhex(record["msg"])
    public_key = bytes.fromhex(record["pk"])
    signed = bytes.fromhex(record["sm"])
    if int(record["mlen"]) != len(message) or int(record["smlen"]) != len(signed):
        raise ValueError("KAT length field does not match the decoded bytes")
    signature_length = int.from_bytes(signed[:2], "big")
    nonce = signed[2:42]
    embedded = signed[42 : 42 + len(message)]
    signature = signed[42 + len(message) :]
    if embedded != message or len(signature) != signature_length or len(nonce) != 40:
        raise ValueError("KAT signed message does not match the submission layout")
    return message, public_key, signature


def check_file(scheme: str, path: Path, kat_header: int, liboqs_header: int) -> dict[str, Any]:
    records = parse_rsp(path)
    verified = 0
    rejected = 0
    headers: dict[str, int] = {}
    failures: list[dict[str, Any]] = []
    with oqs.Signature(scheme) as verifier:
        for record in records:
            message, public_key, signature = extract_signature(record)
            header = signature[0] if signature else None
            headers[hex(header) if header is not None else "empty"] = (
                headers.get(hex(header) if header is not None else "empty", 0) + 1
            )
            accepted = bool(verifier.verify(message, signature, public_key))
            if accepted:
                verified += 1
            else:
                rejected += 1
                if len(failures) < 5:
                    failures.append(
                        {
                            "count": record["count"],
                            "signature_header": header,
                            "signature_bytes": len(signature),
                        }
                    )
    return {
        "scheme": scheme,
        "source": str(path.relative_to(ROOT)),
        "records": len(records),
        "verified": verified,
        "rejected": rejected,
        "kat_signature_header": hex(kat_header),
        "liboqs_signature_header": hex(liboqs_header),
        "observed_headers": headers,
        "sample_rejections": failures,
        "mapping": (
            "signature bytes extracted from the round-3 signed message and passed to liboqs verify without re-encoding"
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json-out", type=Path, default=ROOT / "results" / "falcon_kat.json")
    args = parser.parse_args()
    results = [
        check_file(scheme, KAT_DIR / filename, kat_header, liboqs_header)
        for scheme, filename, kat_header, liboqs_header in CASES
    ]
    report = {
        "meta": {
            "source": "https://falcon-sign.info/falcon-round3.zip",
            "files": [
                "falcon-round3/KAT/falcon512-KAT.rsp",
                "falcon-round3/KAT/falcon1024-KAT.rsp",
            ],
            "liboqs": oqs.oqs_version(),
            "note": (
                "A rejection is reported as a rejection. The script does not "
                "translate the round-3 header 0x20+logn into the liboqs header "
                "0x30+logn."
            ),
        },
        "results": results,
    }
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for row in results:
        print(
            f"{row['scheme']}: verified {row['verified']}/{row['records']}, "
            f"rejected {row['rejected']}, headers {row['observed_headers']}"
        )
    print(f"wrote {args.json_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
