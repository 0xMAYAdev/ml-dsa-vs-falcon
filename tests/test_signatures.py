"""Round-trip and negative tests for ML-DSA and Falcon via liboqs."""

from __future__ import annotations

import oqs
import pytest

from pqsig.schemes import SCHEMES, flip_first_byte, get_scheme_info, require_mechanisms

MESSAGE = b"post-quantum signature test message"


@pytest.fixture(scope="module", autouse=True)
def _require_liboqs_schemes() -> None:
    require_mechanisms()


@pytest.mark.parametrize("scheme", SCHEMES)
def test_round_trip(scheme: str) -> None:
    info = get_scheme_info(scheme)
    with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
        public_key = signer.generate_keypair()
        secret_key = signer.export_secret_key()
        signature = signer.sign(MESSAGE)

        assert len(public_key) == info.public_key_bytes
        assert len(secret_key) == info.secret_key_bytes
        assert 0 < len(signature) <= info.max_signature_bytes
        assert verifier.verify(MESSAGE, signature, public_key) is True


@pytest.mark.parametrize("scheme", SCHEMES)
def test_tampered_message_fails(scheme: str) -> None:
    with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
        public_key = signer.generate_keypair()
        signature = signer.sign(MESSAGE)
        assert verifier.verify(MESSAGE + b" tampered", signature, public_key) is False


@pytest.mark.parametrize("scheme", SCHEMES)
def test_tampered_signature_fails(scheme: str) -> None:
    with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
        public_key = signer.generate_keypair()
        signature = signer.sign(MESSAGE)
        tampered = flip_first_byte(signature)
        assert tampered != signature
        assert verifier.verify(MESSAGE, tampered, public_key) is False


@pytest.mark.parametrize("scheme", SCHEMES)
def test_wrong_public_key_fails(scheme: str) -> None:
    with oqs.Signature(scheme) as signer_a, oqs.Signature(scheme) as signer_b:
        public_a = signer_a.generate_keypair()
        public_b = signer_b.generate_keypair()
        signature = signer_a.sign(MESSAGE)
        assert public_a != public_b
        assert signer_b.verify(MESSAGE, signature, public_b) is False


@pytest.mark.parametrize("scheme", SCHEMES)
def test_truncated_signature_fails(scheme: str) -> None:
    with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
        public_key = signer.generate_keypair()
        signature = signer.sign(MESSAGE)
        truncated = signature[:-1]
        assert verifier.verify(MESSAGE, truncated, public_key) is False


@pytest.mark.parametrize("scheme", SCHEMES)
def test_empty_message_round_trip(scheme: str) -> None:
    with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
        public_key = signer.generate_keypair()
        signature = signer.sign(b"")
        assert verifier.verify(b"", signature, public_key) is True
        assert verifier.verify(b"x", signature, public_key) is False


@pytest.mark.parametrize("scheme", SCHEMES)
def test_wrong_length_public_key_raises(scheme: str) -> None:
    info = get_scheme_info(scheme)
    with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
        public_key = signer.generate_keypair()
        signature = signer.sign(MESSAGE)
        short_key = public_key[:-1]
        assert len(short_key) == info.public_key_bytes - 1
        with pytest.raises(ValueError):
            verifier.verify(MESSAGE, signature, short_key)


def test_library_versions_are_present() -> None:
    assert oqs.oqs_python_version()
    assert oqs.oqs_version()
