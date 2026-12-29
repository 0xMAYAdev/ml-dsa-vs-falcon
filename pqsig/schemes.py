"""Scheme metadata and small wrappers around liboqs-python.

This module does not implement ML-DSA or Falcon. All key generation,
signing, and verification is delegated to liboqs through liboqs-python.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import oqs


# Parameter sets requested by this project. Names match liboqs identifiers.
SCHEMES: tuple[str, ...] = (
    "ML-DSA-44",
    "ML-DSA-65",
    "ML-DSA-87",
    "Falcon-512",
    "Falcon-1024",
)

# liboqs 0.17.0 unpadded Falcon verify accepts a compressed signature that
# has been padded with trailing zero bytes up to these lengths. Those
# lengths are the padded Falcon signature sizes (666 and 1280). A non-zero
# trailing byte is rejected, and a zero pad that does not land on the
# padded length is also rejected.
FALCON_PADDED_SIGNATURE_BYTES: dict[str, int] = {
    "Falcon-512": 666,
    "Falcon-1024": 1280,
}


@dataclass(frozen=True)
class SchemeInfo:
    name: str
    claimed_nist_level: int
    public_key_bytes: int
    secret_key_bytes: int
    max_signature_bytes: int
    is_euf_cma: bool
    is_suf_cma: bool


def require_mechanisms(schemes: Iterable[str] = SCHEMES) -> None:
    enabled = set(oqs.get_enabled_sig_mechanisms())
    missing = [name for name in schemes if name not in enabled]
    if missing:
        raise RuntimeError(
            "liboqs is missing required signature mechanisms: "
            + ", ".join(missing)
        )


def get_scheme_info(name: str) -> SchemeInfo:
    with oqs.Signature(name) as signer:
        details = signer.details
    return SchemeInfo(
        name=name,
        claimed_nist_level=int(details["claimed_nist_level"]),
        public_key_bytes=int(details["length_public_key"]),
        secret_key_bytes=int(details["length_secret_key"]),
        max_signature_bytes=int(details["length_signature"]),
        is_euf_cma=bool(details["is_euf_cma"]),
        is_suf_cma=bool(details["is_suf_cma"]),
    )


def flip_first_byte(data: bytes) -> bytes:
    if not data:
        raise ValueError("cannot tamper with empty input")
    mutated = bytearray(data)
    mutated[0] ^= 0x01
    return bytes(mutated)
