"""Malformed-input and cross-scheme tests. Failures must be clean."""

from __future__ import annotations

import os

import oqs
import pytest

from pqsig.schemes import (
    FALCON_PADDED_SIGNATURE_BYTES,
    SCHEMES,
    get_scheme_info,
    require_mechanisms,
)

MESSAGE = b"robustness test message"
LARGE_MESSAGE = os.urandom(256 * 1024)


@pytest.fixture(scope="module", autouse=True)
def _require_liboqs_schemes() -> None:
    require_mechanisms()


def _verify_rejects_cleanly(
    verifier: oqs.Signature,
    message: bytes,
    signature: bytes,
    public_key: bytes,
) -> None:
    try:
        accepted = verifier.verify(message, signature, public_key)
    except ValueError:
        return
    assert accepted is False


@pytest.mark.parametrize("scheme", SCHEMES)
def test_empty_signature_fails_cleanly(scheme: str) -> None:
    with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
        public_key = signer.generate_keypair()
        _verify_rejects_cleanly(verifier, MESSAGE, b"", public_key)


@pytest.mark.parametrize("scheme", SCHEMES)
def test_random_signature_fails_cleanly(scheme: str) -> None:
    info = get_scheme_info(scheme)
    with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
        public_key = signer.generate_keypair()
        random_sig = os.urandom(info.max_signature_bytes)
        _verify_rejects_cleanly(verifier, MESSAGE, random_sig, public_key)


@pytest.mark.parametrize("scheme", SCHEMES)
def test_random_public_key_fails_cleanly(scheme: str) -> None:
    info = get_scheme_info(scheme)
    with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
        signer.generate_keypair()
        signature = signer.sign(MESSAGE)
        random_pk = os.urandom(info.public_key_bytes)
        _verify_rejects_cleanly(verifier, MESSAGE, signature, random_pk)


@pytest.mark.parametrize("scheme", SCHEMES)
def test_too_long_public_key_raises(scheme: str) -> None:
    with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
        public_key = signer.generate_keypair()
        signature = signer.sign(MESSAGE)
        with pytest.raises(ValueError):
            verifier.verify(MESSAGE, signature, public_key + b"\x00")


@pytest.mark.parametrize("scheme", SCHEMES)
def test_empty_public_key_raises(scheme: str) -> None:
    with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
        signer.generate_keypair()
        signature = signer.sign(MESSAGE)
        with pytest.raises(ValueError):
            verifier.verify(MESSAGE, signature, b"")


@pytest.mark.parametrize("scheme", SCHEMES)
def test_signature_with_trailing_bytes_fails_cleanly(scheme: str) -> None:
    with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
        public_key = signer.generate_keypair()
        signature = signer.sign(MESSAGE)
        # A non-zero trailing byte must be rejected. A trailing zero is not
        # used here: liboqs Falcon verify accepts zero padding up to the
        # padded signature length. That case is covered in Phase 1 tests.
        _verify_rejects_cleanly(verifier, MESSAGE, signature + b"\x01", public_key)
        padded_len = FALCON_PADDED_SIGNATURE_BYTES.get(scheme)
        if padded_len is None or len(signature) + 1 != padded_len:
            _verify_rejects_cleanly(verifier, MESSAGE, signature + b"\x00", public_key)


@pytest.mark.parametrize("scheme", SCHEMES)
def test_large_message_round_trip(scheme: str) -> None:
    with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
        public_key = signer.generate_keypair()
        signature = signer.sign(LARGE_MESSAGE)
        assert verifier.verify(LARGE_MESSAGE, signature, public_key) is True
        assert verifier.verify(LARGE_MESSAGE + b"\x00", signature, public_key) is False


@pytest.mark.parametrize("signer_scheme", SCHEMES)
@pytest.mark.parametrize("verifier_scheme", SCHEMES)
def test_cross_scheme_mismatch_fails_cleanly(
    signer_scheme: str, verifier_scheme: str
) -> None:
    if signer_scheme == verifier_scheme:
        pytest.skip("same-scheme verification is covered by round-trip tests")

    with oqs.Signature(signer_scheme) as signer:
        public_key = signer.generate_keypair()
        signature = signer.sign(MESSAGE)

    with oqs.Signature(verifier_scheme) as verifier:
        _verify_rejects_cleanly(verifier, MESSAGE, signature, public_key)
