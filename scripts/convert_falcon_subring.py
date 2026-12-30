#!/usr/bin/env python3
"""Convert liboqs Falcon keys and signatures into ZKNOX_falcon8 / falcon1024 inputs.

The eight-lane verifiers take:
* the 40-byte salt
* compacted s2
* the public key in the subring form produced by the published ETHFALCON
  helpers ``replay.subring_key`` and ``replay.pack_key``

This script does not reimplement Falcon. It decodes the NIST encodings that
liboqs emits and calls those published helpers.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHONREF = ROOT / "third_party" / "ETHFALCON-exp" / "pythonref"
sys.path.insert(0, str(PYTHONREF))

from sched import Sched  # noqa: E402

from encoding import decompress  # noqa: E402
from replay import compact, pack_key, subring_key  # noqa: E402

PARAMS = {
    512: {"pk_header": 0x09, "sig_header": 0x39, "pk_len": 897},
    1024: {"pk_header": 0x0A, "sig_header": 0x3A, "pk_len": 1793},
}


def decode_pk(pk: bytes, n: int) -> list[int]:
    params = PARAMS[n]
    if pk[0] != params["pk_header"] or len(pk) != params["pk_len"]:
        raise ValueError(f"unexpected Falcon-{n} public key encoding")
    bits = int.from_bytes(pk[1:], "big")
    total = (len(pk) - 1) * 8
    coeffs = [(bits >> (total - 14 * (i + 1))) & 0x3FFF for i in range(n)]
    if any(value >= 12289 for value in coeffs):
        raise ValueError("public key coefficient is not below q")
    return coeffs


def decode_sig(signature: bytes, n: int) -> tuple[bytes, list[int]]:
    params = PARAMS[n]
    if len(signature) < 42 or signature[0] != params["sig_header"]:
        raise ValueError(f"unexpected Falcon-{n} signature encoding")
    salt = signature[1:41]
    compressed = signature[41:]
    s2 = decompress(compressed, len(compressed), n)
    if s2 is False:
        raise ValueError("Falcon signature decompression failed")
    return salt, s2


def convert(pk: bytes, signature: bytes, n: int) -> dict[str, object]:
    schedule = Sched(n)
    coeffs = decode_pk(pk, n)
    try:
        salt, s2 = decode_sig(signature, n)
    except ValueError:
        # Tampered encodings can fail decompression. The Foundry test treats a
        # missing decode as rejection by writing an empty marker file.
        raise
    s2_mod_q = [value % 12289 for value in s2]
    key_words = pack_key(schedule, subring_key(schedule, coeffs))
    s2_words = compact(schedule, s2_mod_q)
    return {
        "n": n,
        "salt": "0x" + salt.hex(),
        "s2": ["0x" + format(word, "064x") for word in s2_words],
        "ntth": ["0x" + format(word, "064x") for word in key_words],
    }


def _read_hex(path: Path) -> bytes:
    return bytes.fromhex(path.read_text(encoding="utf-8").strip())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, choices=(512, 1024), required=True)
    parser.add_argument("--pk", type=Path, required=True)
    parser.add_argument("--sig", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    payload = convert(_read_hex(args.pk), _read_hex(args.sig), args.n)
    args.out.write_text(json.dumps(payload) + "\n", encoding="utf-8")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
