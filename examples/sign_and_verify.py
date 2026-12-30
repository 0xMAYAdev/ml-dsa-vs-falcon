#!/usr/bin/env python3
"""Sign and verify one message with ML-DSA-44 and Falcon-512."""

from __future__ import annotations

import oqs

MESSAGE = b"example message"


def main() -> None:
    for scheme in ("ML-DSA-44", "Falcon-512"):
        with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
            public_key = signer.generate_keypair()
            signature = signer.sign(MESSAGE)
            accepted = verifier.verify(MESSAGE, signature, public_key)
            rejected = verifier.verify(MESSAGE + b"!", signature, public_key)
            print(
                f"{scheme}: pk={len(public_key)} B sig={len(signature)} B "
                f"valid={accepted} tampered_rejected={not rejected}"
            )


if __name__ == "__main__":
    main()
