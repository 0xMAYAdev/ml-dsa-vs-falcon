"""Phase 1 security tests for the liboqs wrapper.

These tests check observed library behaviour: key lengths, rejection of
modified signatures and messages, and repeated sign/verify cycles. They do
not test side channels, constant-time execution, or fault injection, and
they are not a proof that ML-DSA or Falcon is secure.

Existing coverage that this file does not repeat:
- tests/test_signatures.py: one round-trip, first-byte signature flip,
  appended tamper string, wrong key, one-byte truncation, empty message,
  short public key raises ValueError.
- tests/test_robustness.py: empty signature, random max-length signature,
  random public key, trailing signature byte, 256 KiB message, cross-scheme
  mismatch.
"""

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

# FIPS 204 sizes. Falcon lengths are taken from liboqs, because FIPS 206
# was not the source used for those encodings.
FIPS204_SIZES = {
    "ML-DSA-44": {"pk": 1312, "sk": 2560, "sig": 2420},
    "ML-DSA-65": {"pk": 1952, "sk": 4032, "sig": 3309},
    "ML-DSA-87": {"pk": 2592, "sk": 4896, "sig": 4627},
}

MESSAGES = {
    "one_byte": b"\x00",
    "all_zero": bytes(64),
    "all_ff": b"\xff" * 64,
    "binary": bytes(range(256)),
}

DEFAULT_CYCLES = 200
STRESS_CYCLES = 1000


@pytest.fixture(scope="module", autouse=True)
def _require_liboqs_schemes() -> None:
    require_mechanisms()


def _flip_bit(data: bytes, index: int, bit: int = 0) -> bytes:
    mutated = bytearray(data)
    mutated[index] ^= 1 << bit
    return bytes(mutated)


def _verify_is_false(
    verifier: oqs.Signature,
    message: bytes,
    signature: bytes,
    public_key: bytes,
) -> None:
    """Require a boolean rejection. A raise is a test failure here.

    Wrong-length public keys are the known ValueError case and are covered
    by tests/test_signatures.py and tests/test_robustness.py.
    """
    accepted = verifier.verify(message, signature, public_key)
    assert accepted is False


@pytest.mark.parametrize("scheme", SCHEMES)
def test_key_lengths_match_the_scheme(scheme: str) -> None:
    info = get_scheme_info(scheme)
    with oqs.Signature(scheme) as signer:
        public_key = signer.generate_keypair()
        secret_key = signer.export_secret_key()
    assert len(public_key) == info.public_key_bytes
    assert len(secret_key) == info.secret_key_bytes
    if scheme in FIPS204_SIZES:
        expected = FIPS204_SIZES[scheme]
        assert len(public_key) == expected["pk"]
        assert len(secret_key) == expected["sk"]


@pytest.mark.parametrize("scheme", SCHEMES)
def test_fresh_keypairs_differ_and_are_not_all_zero(scheme: str) -> None:
    public_keys: set[bytes] = set()
    secret_keys: set[bytes] = set()
    with oqs.Signature(scheme) as signer:
        for _ in range(32):
            public_key = signer.generate_keypair()
            secret_key = signer.export_secret_key()
            assert public_key != bytes(len(public_key))
            assert secret_key != bytes(len(secret_key))
            public_keys.add(public_key)
            secret_keys.add(secret_key)
    assert len(public_keys) == 32
    assert len(secret_keys) == 32


@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize("label", sorted(MESSAGES))
def test_varied_message_round_trip(scheme: str, label: str) -> None:
    message = MESSAGES[label]
    with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
        public_key = signer.generate_keypair()
        signature = signer.sign(message)
        info = get_scheme_info(scheme)
        assert 0 < len(signature) <= info.max_signature_bytes
        if scheme in FIPS204_SIZES:
            assert len(signature) == FIPS204_SIZES[scheme]["sig"]
        assert verifier.verify(message, signature, public_key) is True


@pytest.mark.parametrize("scheme", SCHEMES)
def test_two_signatures_of_the_same_message_both_verify(scheme: str) -> None:
    """Both signatures must verify. Inequality is observed, not required.

    liboqs ML-DSA signing is hedged by default, and Falcon signing is
    randomized, so two signatures of one message are expected to differ.
    This test does not fail if a future build returns equal signatures,
    because determinism was not the property under test.
    """
    message = b"same message signed twice"
    with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
        public_key = signer.generate_keypair()
        first = signer.sign(message)
        second = signer.sign(message)
        assert verifier.verify(message, first, public_key) is True
        assert verifier.verify(message, second, public_key) is True


@pytest.mark.parametrize("scheme", SCHEMES)
def test_sampled_signature_bit_flips_are_rejected(scheme: str) -> None:
    message = b"sampled signature bit flips"
    with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
        public_key = signer.generate_keypair()
        signature = signer.sign(message)
        positions = sorted({0, len(signature) // 2, len(signature) - 1, len(signature) // 3})
        for index in positions:
            for bit in range(8):
                _verify_is_false(verifier, message, _flip_bit(signature, index, bit), public_key)
        # One bit in every byte, low bit, as a systematic sample.
        for index in range(len(signature)):
            _verify_is_false(verifier, message, _flip_bit(signature, index, 0), public_key)


@pytest.mark.parametrize("scheme", SCHEMES)
def test_malformed_signatures_return_false(scheme: str) -> None:
    """Record the observed liboqs-python behaviour: these cases return False."""
    message = b"malformed signature cases"
    with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
        public_key = signer.generate_keypair()
        signature = signer.sign(message)
        cases = {
            "truncated": signature[:-1],
            "extended_nonzero": signature + b"\x01",
            "all_zero": bytes(len(signature)),
            "random": os.urandom(len(signature)),
            "empty": b"",
        }
        # A single trailing zero is not the Falcon padded-length case unless
        # the original signature is already one byte short of that length.
        # ML-DSA encodings are fixed-length, so any extension must fail.
        padded_len = FALCON_PADDED_SIGNATURE_BYTES.get(scheme)
        if padded_len is None or len(signature) + 1 != padded_len:
            cases["extended_zero"] = signature + b"\x00"
        for name, candidate in cases.items():
            accepted = verifier.verify(message, candidate, public_key)
            assert accepted is False, f"{scheme} {name} returned {accepted!r}"


@pytest.mark.parametrize("scheme", tuple(FALCON_PADDED_SIGNATURE_BYTES))
def test_falcon_zero_padding_to_padded_length_is_accepted(scheme: str) -> None:
    """liboqs Falcon verify accepts zero padding up to the padded length.

    This is observed wrapper behaviour, not a claim that the encoding is
    canonical. NIST/liboqs unpadded Falcon signatures are variable-length.
    The PQClean verifier used by liboqs 0.17.0 accepts trailing zero bytes
    when the resulting length equals the padded signature size.
    """
    padded_len = FALCON_PADDED_SIGNATURE_BYTES[scheme]
    message = b"falcon padded-length acceptance"
    with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
        public_key = signer.generate_keypair()
        signature = b""
        for _ in range(32):
            candidate = signer.sign(message)
            if 0 < len(candidate) < padded_len:
                signature = candidate
                break
        assert signature, f"{scheme}: could not obtain a signature shorter than {padded_len}"
        padded = signature + bytes(padded_len - len(signature))
        assert verifier.verify(message, padded, public_key) is True
        nonzero = signature + bytes(padded_len - len(signature) - 1) + b"\x01"
        assert verifier.verify(message, nonzero, public_key) is False


@pytest.mark.parametrize("scheme", SCHEMES)
def test_signature_from_another_key_returns_false(scheme: str) -> None:
    message = b"signature from another key"
    with oqs.Signature(scheme) as signer_a, oqs.Signature(scheme) as signer_b:
        public_a = signer_a.generate_keypair()
        public_b = signer_b.generate_keypair()
        signature_b = signer_b.sign(message)
        _verify_is_false(signer_a, message, signature_b, public_a)


@pytest.mark.parametrize("scheme", SCHEMES)
def test_sampled_message_bit_flips_are_rejected(scheme: str) -> None:
    message = b"sampled message bit flips!!"
    with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
        public_key = signer.generate_keypair()
        signature = signer.sign(message)
        for index in range(len(message)):
            for bit in range(8):
                _verify_is_false(verifier, _flip_bit(message, index, bit), signature, public_key)
        _verify_is_false(verifier, message + b"\x00", signature, public_key)
        _verify_is_false(verifier, message[:-1], signature, public_key)
        _verify_is_false(verifier, b"a different message", signature, public_key)


@pytest.mark.parametrize("scheme", SCHEMES)
def test_repeated_sign_verify_cycles(scheme: str) -> None:
    cycles = STRESS_CYCLES if os.environ.get("PQSIG_STRESS") == "1" else DEFAULT_CYCLES
    with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
        public_key = signer.generate_keypair()
        for index in range(cycles):
            message = f"{scheme}-cycle-{index}".encode()
            signature = signer.sign(message)
            assert verifier.verify(message, signature, public_key) is True
            assert verifier.verify(message + b"!", signature, public_key) is False


@pytest.mark.stress
@pytest.mark.parametrize("scheme", SCHEMES)
def test_exhaustive_signature_bit_flips(scheme: str) -> None:
    if os.environ.get("PQSIG_STRESS") != "1":
        pytest.skip("set PQSIG_STRESS=1 to flip every signature bit")
    message = b"exhaustive signature bit flips"
    with oqs.Signature(scheme) as signer, oqs.Signature(scheme) as verifier:
        public_key = signer.generate_keypair()
        signature = signer.sign(message)
        for index in range(len(signature)):
            for bit in range(8):
                _verify_is_false(verifier, message, _flip_bit(signature, index, bit), public_key)
