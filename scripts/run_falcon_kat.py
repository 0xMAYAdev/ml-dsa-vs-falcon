#!/usr/bin/env python3
"""Verify Falcon round-3 KAT signatures with liboqs after a format conversion.

The KAT ``sm`` field is the attached signed message written by the round-3
reference ``crypto_sign``:

    signature length     2 bytes, big-endian, including the header byte
    nonce                40 bytes
    message              mlen bytes
    signature            sig_len bytes

``crypto_sign_open`` in
``falcon-round3/Reference_Implementation/falcon{512,1024}/falcon{512,1024}int/nist.c``
reads that length, requires ``esig[0] == 0x20 + logn``, and passes
``esig + 1`` of length ``sig_len - 1`` to ``comp_decode``. The nonce is the
40 bytes immediately after the length field. It is not inside the signature.

liboqs 0.17.0 detached verification expects:

    0x30 + logn || nonce (40 bytes) || compressed signature

The conversion keeps the compressed bytes and the nonce unchanged. It
replaces the round-3 header ``0x20 + logn`` with the liboqs header
``0x30 + logn`` and places the nonce after that header. A tampered copy of
each converted signature is checked as a negative control.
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
NONCE_LEN = 40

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


def convert_record(record: dict[str, str], kat_header: int, liboqs_header: int) -> tuple[bytes, bytes, bytes]:
    """Return message, public key, and the liboqs detached signature."""
    message = bytes.fromhex(record["msg"])
    public_key = bytes.fromhex(record["pk"])
    signed = bytes.fromhex(record["sm"])
    if int(record["mlen"]) != len(message) or int(record["smlen"]) != len(signed):
        raise ValueError("KAT length field does not match the decoded bytes")
    if len(signed) < 2 + NONCE_LEN:
        raise ValueError("KAT signed message is shorter than the reference header")
    signature_length = int.from_bytes(signed[:2], "big")
    if signature_length < 1 or signature_length > len(signed) - 2 - NONCE_LEN:
        raise ValueError("KAT signature length is outside the signed message")
    nonce = signed[2 : 2 + NONCE_LEN]
    message_length = len(signed) - 2 - NONCE_LEN - signature_length
    embedded = signed[2 + NONCE_LEN : 2 + NONCE_LEN + message_length]
    signature = signed[2 + NONCE_LEN + message_length :]
    if embedded != message or len(signature) != signature_length:
        raise ValueError("KAT signed message does not match the reference layout")
    if signature[0] != kat_header:
        raise ValueError(f"KAT signature header {signature[0]:#x} is not {kat_header:#x}")
    detached = bytes([liboqs_header]) + nonce + signature[1:]
    return message, public_key, detached


def check_file(scheme: str, path: Path, kat_header: int, liboqs_header: int) -> dict[str, Any]:
    records = parse_rsp(path)
    verified = 0
    rejected = 0
    tampered_rejected = 0
    failures: list[dict[str, Any]] = []
    with oqs.Signature(scheme) as verifier:
        for record in records:
            message, public_key, detached = convert_record(record, kat_header, liboqs_header)
            if verifier.verify(message, detached, public_key):
                verified += 1
            else:
                rejected += 1
                if len(failures) < 5:
                    failures.append({"count": record["count"], "signature_bytes": len(detached)})
            tampered = bytearray(detached)
            tampered[-1] ^= 0x01
            if not verifier.verify(message, bytes(tampered), public_key):
                tampered_rejected += 1
    return {
        "scheme": scheme,
        "source": str(path.relative_to(ROOT)),
        "records": len(records),
        "verified": verified,
        "rejected": rejected,
        "tampered_rejected": tampered_rejected,
        "kat_signature_header": hex(kat_header),
        "liboqs_signature_header": hex(liboqs_header),
        "sample_failures": failures,
        "conversion": (
            "sm layout from reference crypto_sign_open: 2-byte big-endian length "
            "including the header, 40-byte nonce, message, signature. "
            "Detached form is liboqs header || nonce || compressed signature."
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
            "format_source": (
                "falcon-round3/Reference_Implementation/falcon512/falcon512int/nist.c "
                "and falcon1024/falcon1024int/nist.c, crypto_sign and crypto_sign_open"
            ),
            "liboqs": oqs.oqs_version(),
            "note": (
                "The compressed signature bytes and the nonce are unchanged. "
                "Only the header byte and the detached layout differ from the "
                "attached KAT signed message."
            ),
        },
        "results": results,
    }
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    failed = False
    for row in results:
        print(
            f"{row['scheme']}: verified {row['verified']}/{row['records']}, "
            f"tampered rejected {row['tampered_rejected']}/{row['records']}"
        )
        if row["verified"] != row["records"] or row["tampered_rejected"] != row["records"]:
            failed = True
    print(f"wrote {args.json_out}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
