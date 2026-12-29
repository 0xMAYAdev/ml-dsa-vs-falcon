#!/usr/bin/env python3
"""Generate liboqs keys and signatures for the Foundry verifier tests.

ML-DSA public keys are expanded with the published ZKNox JS helpers.
Falcon keys and signatures are written in the liboqs / NIST encodings;
the Foundry test converts them with the published ETHFALCON helpers.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import oqs

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "evm" / "fixtures"
MESSAGE = b"ml-dsa-vs-falcon onchain message"
EXPAND = ROOT / "scripts" / "expand_mldsa.mjs"


def _write_hex(path: Path, data: bytes) -> None:
    path.write_text(data.hex() + "\n", encoding="utf-8")


def _tamper(signature: bytes) -> bytes:
    mutated = bytearray(signature)
    mutated[-1] ^= 0x01
    return bytes(mutated)


def prepare_mldsa(level: str) -> None:
    scheme = f"ML-DSA-{level}"
    with oqs.Signature(scheme) as signer:
        public_key = signer.generate_keypair()
        signature = signer.sign(MESSAGE)
    if not oqs.Signature(scheme).verify(MESSAGE, signature, public_key):
        raise RuntimeError(f"{scheme}: liboqs rejected its own signature")

    prefix = FIXTURES / f"mldsa{level}"
    _write_hex(prefix.with_name(prefix.name + "_pk.hex"), public_key)
    _write_hex(prefix.with_name(prefix.name + "_sig.hex"), signature)
    _write_hex(prefix.with_name(prefix.name + "_sig_tampered.hex"), _tamper(signature))
    (FIXTURES / f"mldsa{level}_msg.hex").write_text(MESSAGE.hex() + "\n", encoding="utf-8")
    subprocess.run(
        [
            "node",
            str(EXPAND),
            level,
            str(prefix.with_name(prefix.name + "_pk.hex")),
            str(prefix.with_name(prefix.name + "_pk_expanded.hex")),
        ],
        check=True,
        cwd=ROOT,
    )


def prepare_falcon512() -> None:
    with oqs.Signature("Falcon-512") as signer:
        public_key = signer.generate_keypair()
        signature = signer.sign(MESSAGE)
    if not oqs.Signature("Falcon-512").verify(MESSAGE, signature, public_key):
        raise RuntimeError("Falcon-512: liboqs rejected its own signature")
    if public_key[0] != 0x09 or len(public_key) != 897:
        raise RuntimeError("Falcon-512 public key is not the NIST 897-byte encoding")
    if signature[0] != 0x39:
        raise RuntimeError(
            f"Falcon-512 signature header is 0x{signature[0]:02x}, expected detached compressed 0x39"
        )
    _write_hex(FIXTURES / "falcon512_pk.hex", public_key)
    _write_hex(FIXTURES / "falcon512_sig.hex", signature)
    _write_hex(FIXTURES / "falcon512_sig_tampered.hex", _tamper(signature))
    (FIXTURES / "falcon512_msg.hex").write_text(MESSAGE.hex() + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--only",
        choices=("mldsa", "falcon", "all"),
        default="all",
    )
    args = parser.parse_args()
    FIXTURES.mkdir(parents=True, exist_ok=True)
    if args.only in ("mldsa", "all"):
        for level in ("44", "65", "87"):
            prepare_mldsa(level)
            print(f"wrote ML-DSA-{level} fixtures")
    if args.only in ("falcon", "all"):
        prepare_falcon512()
        print("wrote Falcon-512 fixtures")
    return 0


if __name__ == "__main__":
    sys.exit(main())
