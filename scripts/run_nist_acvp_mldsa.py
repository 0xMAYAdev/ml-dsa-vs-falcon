#!/usr/bin/env python3
"""Check liboqs ML-DSA against NIST ACVP FIPS 204 gen-val vectors.

Public liboqs verify implements the external pure ML-DSA interface, including
a context string. Those sigVer groups are checked with
``Signature.verify_with_ctx_str``.

The installed liboqs 0.17.0 headers do not declare seed key generation or
deterministic signing. The shared library does export the mldsa-native
internal symbols. Key generation and deterministic signature generation use
those exported symbols through ctypes. Hedged signature generation draws a
fresh random seed, so those groups are counted and not compared.

HashML-DSA and the internal interface are outside the public liboqs verify
API. They are checked separately against the exported internal verify
symbols, and they are not reported as public-API passes.
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import platform
import sys
from pathlib import Path
from typing import Any

import oqs

ROOT = Path(__file__).resolve().parents[1]
VECTOR_DIR = ROOT / "third_party" / "nist" / "acvp"
LIB_CANDIDATES = (
    Path.home() / "_oqs" / "lib" / "liboqs.so",
    Path("/usr/local/lib/liboqs.so"),
    Path("/usr/lib/liboqs.so"),
)

SIZES = {
    "ML-DSA-44": {"pk": 1312, "sk": 2560, "sig": 2420, "token": "44"},
    "ML-DSA-65": {"pk": 1952, "sk": 4032, "sig": 3309, "token": "65"},
    "ML-DSA-87": {"pk": 2592, "sk": 4896, "sig": 4627, "token": "87"},
}

PREHASH = {
    "SHA2-224": (1, 28),
    "SHA2-256": (2, 32),
    "SHA2-384": (3, 48),
    "SHA2-512": (4, 64),
    "SHA2-512/224": (5, 28),
    "SHA2-512/256": (6, 32),
    "SHA3-224": (7, 28),
    "SHA3-256": (8, 32),
    "SHA3-384": (9, 48),
    "SHA3-512": (10, 64),
    "SHAKE-128": (11, 32),
    "SHAKE-256": (12, 64),
}


def _hx(value: str) -> bytes:
    return bytes.fromhex(value) if value else b""


def _load_lib() -> ctypes.CDLL:
    for path in LIB_CANDIDATES:
        if path.exists():
            return ctypes.CDLL(str(path))
    raise FileNotFoundError("liboqs shared library not found")


def _symbol(lib: ctypes.CDLL, level: str, name: str) -> Any:
    token = SIZES[level]["token"]
    machine = platform.machine().lower()
    suffixes = []
    if machine in {"x86_64", "amd64"}:
        suffixes.append("X86_64")
    suffixes.append("C")
    last_error: Exception | None = None
    for suffix in suffixes:
        symbol = f"PQCP_MLDSA_NATIVE_MLDSA{token}_{suffix}_{name}"
        try:
            return getattr(lib, symbol)
        except AttributeError as exc:
            last_error = exc
    raise AttributeError(f"no exported {name} symbol for {level}") from last_error


def _prehash(message: bytes, hash_alg: str) -> bytes:
    if hash_alg == "SHAKE-128":
        return hashlib.shake_128(message).digest(32)
    if hash_alg == "SHAKE-256":
        return hashlib.shake_256(message).digest(64)
    digest_name = {
        "SHA2-224": "sha224",
        "SHA2-256": "sha256",
        "SHA2-384": "sha384",
        "SHA2-512": "sha512",
        "SHA2-512/224": "sha512_224",
        "SHA2-512/256": "sha512_256",
        "SHA3-224": "sha3_224",
        "SHA3-256": "sha3_256",
        "SHA3-384": "sha3_384",
        "SHA3-512": "sha3_512",
    }[hash_alg]
    return hashlib.new(digest_name, message).digest()


class Counters:
    def __init__(self) -> None:
        self.checked = 0
        self.matched = 0
        self.disagreements: list[dict[str, Any]] = []

    def add(self, ok: bool, detail: dict[str, Any]) -> None:
        self.checked += 1
        if ok:
            self.matched += 1
        elif len(self.disagreements) < 20:
            self.disagreements.append(detail)

    def as_dict(self) -> dict[str, Any]:
        return {
            "checked": self.checked,
            "matched": self.matched,
            "disagreements": self.disagreements,
        }


def check_sigver_public(payload: dict[str, Any]) -> dict[str, Any]:
    counters = Counters()
    skipped: dict[str, int] = {}
    for group in payload["testGroups"]:
        label = (
            f"{group['parameterSet']}|{group['signatureInterface']}|{group['preHash']}|externalMu={group['externalMu']}"
        )
        if not (
            group["signatureInterface"] == "external" and group["preHash"] == "pure" and group["externalMu"] is False
        ):
            skipped[label] = skipped.get(label, 0) + len(group["tests"])
            continue
        scheme = group["parameterSet"]
        with oqs.Signature(scheme) as verifier:
            for test in group["tests"]:
                message = _hx(test["message"])
                signature = _hx(test["signature"])
                context = _hx(test.get("context", ""))
                public_key = _hx(test["pk"])
                expected = bool(test["testPassed"])
                try:
                    actual = bool(verifier.verify_with_ctx_str(message, signature, context, public_key))
                except Exception:
                    actual = False
                counters.add(
                    actual == expected,
                    {
                        "tgId": group["tgId"],
                        "tcId": test["tcId"],
                        "expected": expected,
                        "actual": actual,
                        "reason": test.get("reason"),
                    },
                )
    return {
        "interface": "public liboqs verify_with_ctx_str, external pure ML-DSA",
        **counters.as_dict(),
        "skipped_groups": skipped,
    }


def check_sigver_internal(lib: ctypes.CDLL, payload: dict[str, Any]) -> dict[str, Any]:
    counters = Counters()
    skipped: dict[str, int] = {}
    for group in payload["testGroups"]:
        scheme = group["parameterSet"]
        internal = group["signatureInterface"] == "internal"
        prehash = group["signatureInterface"] == "external" and group["preHash"] == "preHash"
        if not (internal or prehash):
            continue
        if prehash:
            verify = _symbol(lib, scheme, "verify_pre_hash_internal")
            verify.argtypes = [
                ctypes.c_char_p,
                ctypes.c_char_p,
                ctypes.c_size_t,
                ctypes.c_char_p,
                ctypes.c_size_t,
                ctypes.c_char_p,
                ctypes.c_int,
            ]
            verify.restype = ctypes.c_int
        else:
            verify = _symbol(lib, scheme, "verify_internal")
            verify.argtypes = [
                ctypes.c_char_p,
                ctypes.c_char_p,
                ctypes.c_size_t,
                ctypes.c_char_p,
                ctypes.c_size_t,
                ctypes.c_char_p,
                ctypes.c_int,
            ]
            verify.restype = ctypes.c_int
        for test in group["tests"]:
            signature = _hx(test["signature"])
            public_key = _hx(test["pk"])
            expected = bool(test["testPassed"])
            if group["externalMu"]:
                message = _hx(test["mu"])
                prefix = b""
                external_mu = 1
                rc = verify(
                    signature,
                    message,
                    len(message),
                    prefix,
                    len(prefix),
                    public_key,
                    external_mu,
                )
            elif prehash:
                if len(signature) != SIZES[scheme]["sig"] or len(public_key) != SIZES[scheme]["pk"]:
                    actual = False
                    counters.add(
                        actual == expected,
                        {"tgId": group["tgId"], "tcId": test["tcId"], "expected": expected, "actual": actual},
                    )
                    continue
                digest = _prehash(_hx(test["message"]), test["hashAlg"])
                context = _hx(test.get("context", ""))
                alg = PREHASH[test["hashAlg"]][0]
                rc = verify(
                    signature,
                    digest,
                    len(digest),
                    context,
                    len(context),
                    public_key,
                    alg,
                )
            else:
                message = _hx(test["message"])
                rc = verify(
                    signature,
                    message,
                    len(message),
                    b"",
                    0,
                    public_key,
                    0,
                )
            actual = rc == 0
            counters.add(
                actual == expected,
                {
                    "tgId": group["tgId"],
                    "tcId": test["tcId"],
                    "expected": expected,
                    "actual": actual,
                    "reason": test.get("reason"),
                },
            )
    return {
        "interface": "exported mldsa-native verify_internal / verify_pre_hash_internal",
        "note": "These groups are not the public liboqs verify API.",
        **counters.as_dict(),
        "skipped_groups": skipped,
    }


def check_keygen(lib: ctypes.CDLL, payload: dict[str, Any]) -> dict[str, Any]:
    counters = Counters()
    for group in payload["testGroups"]:
        scheme = group["parameterSet"]
        sizes = SIZES[scheme]
        keypair = _symbol(lib, scheme, "keypair_internal")
        keypair.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p]
        keypair.restype = ctypes.c_int
        for test in group["tests"]:
            public_key = ctypes.create_string_buffer(sizes["pk"])
            secret_key = ctypes.create_string_buffer(sizes["sk"])
            rc = keypair(public_key, secret_key, _hx(test["seed"]))
            ok = (
                rc == 0
                and public_key.raw[: sizes["pk"]] == _hx(test["pk"])
                and secret_key.raw[: sizes["sk"]] == _hx(test["sk"])
            )
            counters.add(ok, {"tgId": group["tgId"], "tcId": test["tcId"], "rc": rc})
    return {
        "interface": "exported keypair_internal(pk, sk, seed)",
        **counters.as_dict(),
    }


def check_siggen(lib: ctypes.CDLL, payload: dict[str, Any]) -> dict[str, Any]:
    counters = Counters()
    skipped_hedged = 0
    rnd = bytes(32)
    for group in payload["testGroups"]:
        if not group["deterministic"]:
            skipped_hedged += len(group["tests"])
            continue
        scheme = group["parameterSet"]
        sizes = SIZES[scheme]
        if group["signatureInterface"] == "external" and group["preHash"] == "preHash":
            signer = _symbol(lib, scheme, "signature_pre_hash_internal")
            signer.argtypes = [
                ctypes.c_char_p,
                ctypes.c_char_p,
                ctypes.c_size_t,
                ctypes.c_char_p,
                ctypes.c_size_t,
                ctypes.c_char_p,
                ctypes.c_char_p,
                ctypes.c_int,
            ]
            signer.restype = ctypes.c_int
            mode = "prehash"
        else:
            signer = _symbol(lib, scheme, "signature_internal")
            signer.argtypes = [
                ctypes.c_char_p,
                ctypes.c_char_p,
                ctypes.c_size_t,
                ctypes.c_char_p,
                ctypes.c_size_t,
                ctypes.c_char_p,
                ctypes.c_char_p,
                ctypes.c_int,
            ]
            signer.restype = ctypes.c_int
            mode = "internal"
        for test in group["tests"]:
            signature = ctypes.create_string_buffer(sizes["sig"])
            secret_key = _hx(test["sk"])
            if mode == "prehash":
                digest = _prehash(_hx(test["message"]), test["hashAlg"])
                context = _hx(test.get("context", ""))
                rc = signer(
                    signature,
                    digest,
                    len(digest),
                    context,
                    len(context),
                    rnd,
                    secret_key,
                    PREHASH[test["hashAlg"]][0],
                )
            elif group["externalMu"]:
                message = _hx(test["mu"])
                rc = signer(signature, message, len(message), b"", 0, rnd, secret_key, 1)
            elif group["signatureInterface"] == "internal":
                message = _hx(test["message"])
                rc = signer(signature, message, len(message), b"", 0, rnd, secret_key, 0)
            else:
                message = _hx(test["message"])
                context = _hx(test.get("context", ""))
                prefix = bytes([0, len(context)]) + context
                rc = signer(
                    signature,
                    message,
                    len(message),
                    prefix,
                    len(prefix),
                    rnd,
                    secret_key,
                    0,
                )
            ok = rc == 0 and signature.raw[: sizes["sig"]] == _hx(test["signature"])
            counters.add(
                ok,
                {"tgId": group["tgId"], "tcId": test["tcId"], "rc": rc, "mode": mode},
            )
    return {
        "interface": "exported deterministic signature_internal / signature_pre_hash_internal, rnd = 32 zero bytes",
        "hedged_groups_skipped": skipped_hedged,
        "hedged_note": "Hedged signing samples a fresh rnd, so the ACVP signature cannot be reproduced.",
        **counters.as_dict(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json-out", type=Path, default=ROOT / "results" / "nist_acvp_mldsa.json")
    args = parser.parse_args()

    lib = _load_lib()
    sigver = json.loads((VECTOR_DIR / "ML-DSA-sigVer-FIPS204-internalProjection.json").read_text())
    keygen = json.loads((VECTOR_DIR / "ML-DSA-keyGen-FIPS204-internalProjection.json").read_text())
    siggen = json.loads((VECTOR_DIR / "ML-DSA-sigGen-FIPS204-internalProjection.json").read_text())

    report = {
        "meta": {
            "source": "https://github.com/usnistgov/ACVP-Server/tree/master/gen-val/json-files",
            "files": [
                "ML-DSA-keyGen-FIPS204/internalProjection.json",
                "ML-DSA-sigGen-FIPS204/internalProjection.json",
                "ML-DSA-sigVer-FIPS204/internalProjection.json",
            ],
            "liboqs": oqs.oqs_version(),
            "liboqs_python": oqs.oqs_python_version(),
            "public_header_note": (
                "sig_ml_dsa.h declares keypair, sign, verify, and context variants. "
                "It does not declare keypair_internal or signature_internal. "
                "Those symbols are exported by liboqs.so and are called through ctypes."
            ),
        },
        "sigver_public": check_sigver_public(sigver),
        "sigver_internal": check_sigver_internal(lib, sigver),
        "keygen": check_keygen(lib, keygen),
        "siggen_deterministic": check_siggen(lib, siggen),
    }
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    failed = False
    for name in ("sigver_public", "sigver_internal", "keygen", "siggen_deterministic"):
        block = report[name]
        print(
            f"{name}: {block['matched']}/{block['checked']} matched, "
            f"{len(block['disagreements'])} disagreements recorded"
        )
        if block["matched"] != block["checked"]:
            failed = True
    print(f"wrote {args.json_out}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
