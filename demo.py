#!/usr/bin/env python3
"""Generate, sign, verify, and tamper-check ML-DSA and Falcon signatures."""

from __future__ import annotations

import sys

import oqs

from pqsig.schemes import SCHEMES, flip_first_byte, get_scheme_info, require_mechanisms

MESSAGE = b"ml-dsa-vs-falcon demo message"


def _status(ok: bool) -> str:
    return "PASS" if ok else "FAIL"


def run_scheme(name: str) -> bool:
    info = get_scheme_info(name)
    print(f"=== {name} (claimed NIST level {info.claimed_nist_level}) ===")

    with oqs.Signature(name) as signer, oqs.Signature(name) as verifier:
        public_key = signer.generate_keypair()
        secret_key = signer.export_secret_key()
        signature = signer.sign(MESSAGE)

        key_ok = (
            len(public_key) == info.public_key_bytes
            and len(secret_key) == info.secret_key_bytes
        )
        print(
            f"  [{_status(key_ok)}] keypair generated  "
            f"pk={len(public_key)} B  sk={len(secret_key)} B"
        )

        sig_ok = 0 < len(signature) <= info.max_signature_bytes
        print(
            f"  [{_status(sig_ok)}] signature created  "
            f"sig={len(signature)} B  (library max {info.max_signature_bytes} B)"
        )

        valid = verifier.verify(MESSAGE, signature, public_key)
        print(f"  [{_status(valid)}] verify original message + signature")

        tampered_message = MESSAGE + b"!"
        message_rejected = not verifier.verify(tampered_message, signature, public_key)
        print(
            f"  [{_status(message_rejected)}] tampered message rejected "
            f"(verify returned {not message_rejected})"
        )

        tampered_signature = flip_first_byte(signature)
        signature_rejected = not verifier.verify(
            MESSAGE, tampered_signature, public_key
        )
        print(
            f"  [{_status(signature_rejected)}] tampered signature rejected "
            f"(verify returned {not signature_rejected})"
        )

    scheme_ok = (
        key_ok and sig_ok and valid and message_rejected and signature_rejected
    )
    print(f"  RESULT: {'PASS' if scheme_ok else 'FAIL'}")
    print()
    return scheme_ok


def main() -> int:
    print("ML-DSA vs Falcon demo")
    print(f"liboqs-python {oqs.oqs_python_version()}  |  liboqs {oqs.oqs_version()}")
    print(f"message: {MESSAGE!r}")
    print()

    require_mechanisms()
    results = [run_scheme(name) for name in SCHEMES]
    passed = sum(results)
    total = len(results)
    print(f"SUMMARY: {passed}/{total} schemes passed")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
