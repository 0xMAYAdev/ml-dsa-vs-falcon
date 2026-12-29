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


def _tamper_falcon(signature: bytes, scheme: str, message: bytes, public_key: bytes) -> bytes:
    """Flip a compressed-signature byte that changes the decoded polynomial.

    The last byte can be unused padding, so a last-byte flip may leave the
    decoded s2 unchanged. Search from the first compressed byte onward.
    """
    for index in range(41, len(signature)):
        mutated = bytearray(signature)
        mutated[index] ^= 0x01
        candidate = bytes(mutated)
        if not oqs.Signature(scheme).verify(message, candidate, public_key):
            return candidate
    raise RuntimeError(f"{scheme}: could not find a signature byte whose flip is rejected")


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
    if level == "44":
        user_op_hash = __import__("hashlib").sha256(b"ml-dsa-vs-falcon userOpHash").digest()
        with oqs.Signature(scheme) as signer:
            # Re-create the same key is not possible here; sign a fresh key for
            # the account fixture so the signature matches the stored key.
            account_pk = signer.generate_keypair()
            account_sig = signer.sign(user_op_hash)
        if not oqs.Signature(scheme).verify(user_op_hash, account_sig, account_pk):
            raise RuntimeError("ML-DSA-44 account fixture failed liboqs verification")
        _write_hex(FIXTURES / "mldsa44_account_pk.hex", account_pk)
        _write_hex(FIXTURES / "mldsa44_account_sig.hex", account_sig)
        _write_hex(FIXTURES / "mldsa44_account_sig_tampered.hex", _tamper(account_sig))
        (FIXTURES / "mldsa44_userophash.hex").write_text(user_op_hash.hex() + "\n", encoding="utf-8")
        subprocess.run(
            [
                "node",
                str(EXPAND),
                "44",
                str(FIXTURES / "mldsa44_account_pk.hex"),
                str(FIXTURES / "mldsa44_account_pk_expanded.hex"),
            ],
            check=True,
            cwd=ROOT,
        )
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
    _write_hex(
        FIXTURES / "falcon512_sig_tampered.hex",
        _tamper_falcon(signature, "Falcon-512", MESSAGE, public_key),
    )
    (FIXTURES / "falcon512_msg.hex").write_text(MESSAGE.hex() + "\n", encoding="utf-8")
    _convert_subring(512, "falcon512")


def prepare_falcon1024() -> None:
    with oqs.Signature("Falcon-1024") as signer:
        public_key = signer.generate_keypair()
        signature = signer.sign(MESSAGE)
    if not oqs.Signature("Falcon-1024").verify(MESSAGE, signature, public_key):
        raise RuntimeError("Falcon-1024: liboqs rejected its own signature")
    if public_key[0] != 0x0A or len(public_key) != 1793:
        raise RuntimeError("Falcon-1024 public key is not the NIST 1793-byte encoding")
    if signature[0] != 0x3A:
        raise RuntimeError(
            f"Falcon-1024 signature header is 0x{signature[0]:02x}, expected detached compressed 0x3a"
        )
    _write_hex(FIXTURES / "falcon1024_pk.hex", public_key)
    _write_hex(FIXTURES / "falcon1024_sig.hex", signature)
    _write_hex(
        FIXTURES / "falcon1024_sig_tampered.hex",
        _tamper_falcon(signature, "Falcon-1024", MESSAGE, public_key),
    )
    (FIXTURES / "falcon1024_msg.hex").write_text(MESSAGE.hex() + "\n", encoding="utf-8")
    _convert_subring(1024, "falcon1024")


def _convert_subring(n: int, prefix: str) -> None:
    converter = ROOT / "scripts" / "convert_falcon_subring.py"
    for kind in ("sig", "sig_tampered"):
        out = FIXTURES / f"{prefix}_{kind}_subring.json"
        proc = subprocess.run(
            [
                sys.executable,
                str(converter),
                "--n",
                str(n),
                "--pk",
                str(FIXTURES / f"{prefix}_pk.hex"),
                "--sig",
                str(FIXTURES / f"{prefix}_{kind}.hex"),
                "--out",
                str(out),
            ],
            check=False,
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            if kind != "sig_tampered":
                raise RuntimeError(proc.stdout + proc.stderr)
            out.write_text('{"decode_failed": true}\n', encoding="utf-8")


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
        prepare_falcon1024()
        print("wrote Falcon-1024 fixtures")
    return 0


if __name__ == "__main__":
    sys.exit(main())
