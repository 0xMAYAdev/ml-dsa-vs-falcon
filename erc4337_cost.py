#!/usr/bin/env python3
"""Model ERC-4337 authorization cost from measured and cited inputs.

The model is deliberately narrow. For one UserOperation signature check it
adds:

* EIP-2028 calldata gas for the bytes the verifier actually consumes
* verification gas

It does not add the 21,000 gas transaction base cost, EntryPoint overhead,
bundler fees, storage writes, or L1 data fees on a rollup.

Calldata bytes:
* ECDSA: a 65-byte signature. The public key is recovered, not sent.
* ML-DSA, key stored: the FIPS 204 signature. The expanded key is assumed
  already stored by the account, matching the verifier's calldata argument
  only when the account does not resend the key.
* ML-DSA, key sent: expanded public key plus FIPS signature, which is what
  the vendored verifier reads on every call if the account does not store
  the key.
* Falcon-512, key stored: 40-byte salt plus compacted s2 (1,024 bytes).
* Falcon-512, key sent: compacted NTT public key (1,024 bytes) plus salt
  plus compacted s2.
* Experimental falcon8 and falcon1024: the packed salt, compacted s2, and
  subring key words written by ``scripts/convert_falcon_subring.py``. Those
  verifiers are experimental and unaudited.

Verification gas:
* ECDSA: 3,000 gas ecrecover precompile, cited, not measured here.
* ML-DSA, Falcon-512, and the experimental Falcon verifiers: medians from
  results/onchain_gas.json, measured in this repository.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from pqsig.calldata import describe_bytes

ROOT = Path(__file__).resolve().parent
FIXTURES = ROOT / "evm" / "fixtures"

# Cited, not measured in this repository.
# https://ethereum.github.io/yellowpaper/paper.pdf  (Appendix G / precompiled contracts)
# Also listed by geth as params.EcrecoverGas = 3000.
ECRECOVER_PRECOMPILE_GAS = 3000


def _read_hex(path: Path) -> bytes:
    return bytes.fromhex(path.read_text(encoding="utf-8").strip())


def _words_to_bytes(words: list[str]) -> bytes:
    return b"".join(int(word, 16).to_bytes(32, "big") for word in words)


def _packed_subring(path: Path) -> dict[str, bytes]:
    """Return the packed verifier inputs written by convert_falcon_subring.py."""
    if not path.exists():
        raise RuntimeError(f"missing {path}; run scripts/prepare_onchain_vectors.py")
    payload = json.loads(path.read_text(encoding="utf-8"))
    salt = bytes.fromhex(str(payload["salt"]).removeprefix("0x"))
    signature = salt + _words_to_bytes(list(payload["s2"]))
    key = _words_to_bytes(list(payload["ntth"]))
    if len(salt) != 40 or len(signature) <= 40 or len(key) == 0:
        raise RuntimeError(f"unexpected packed Falcon inputs in {path}")
    return {"signature": signature, "key": key}


def _ecdsa_signature() -> bytes:
    """Return one real 65-byte secp256k1 signature from Foundry's cast."""
    env_path = str(Path.home() / ".foundry" / "bin")
    env = {**__import__("os").environ, "PATH": env_path + ":" + __import__("os").environ.get("PATH", "")}
    wallet = subprocess.run(
        ["cast", "wallet", "new"],
        check=True,
        capture_output=True,
        text=True,
        env=env,
    )
    private_key = None
    for line in wallet.stdout.splitlines():
        if "Private" in line:
            private_key = line.split()[-1]
        elif "\t" in line:
            private_key = line.split("\t")[-1].strip()
    if not private_key or not private_key.startswith("0x"):
        raise RuntimeError(f"could not parse cast wallet new output:\n{wallet.stdout}")
    signed = subprocess.run(
        ["cast", "wallet", "sign", "--private-key", private_key, "ml-dsa-vs-falcon ecdsa"],
        check=True,
        capture_output=True,
        text=True,
        env=env,
    )
    sig_hex = signed.stdout.strip()
    signature = bytes.fromhex(sig_hex.removeprefix("0x"))
    if len(signature) != 65:
        raise RuntimeError(f"expected 65-byte ECDSA signature, got {len(signature)}")
    return signature


def _row(name: str, calldata: bytes, verify_gas: int, verify_source: str) -> dict[str, object]:
    info = describe_bytes(calldata)
    return {
        "scenario": name,
        "calldata_bytes": info["length_bytes"],
        "calldata_zero_bytes": info["zero_bytes"],
        "calldata_nonzero_bytes": info["nonzero_bytes"],
        "eip2028_calldata_gas": info["eip2028_calldata_gas"],
        "verification_gas": verify_gas,
        "verification_gas_source": verify_source,
        "authorization_gas": info["eip2028_calldata_gas"] + verify_gas,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gas-json", type=Path, default=ROOT / "results" / "onchain_gas.json")
    parser.add_argument("--json-out", type=Path, default=ROOT / "results" / "erc4337_cost.json")
    args = parser.parse_args()

    if not (FIXTURES / "mldsa44_sig.hex").exists():
        subprocess.run([sys.executable, str(ROOT / "scripts" / "prepare_onchain_vectors.py")], check=True)

    gas = json.loads(args.gas_json.read_text(encoding="utf-8"))
    measured = gas["results"]

    ecdsa_sig = _ecdsa_signature()
    rows = [
        _row(
            "ECDSA stored key, 65-byte signature",
            ecdsa_sig,
            ECRECOVER_PRECOMPILE_GAS,
            "cited ecrecover precompile cost, 3000 gas",
        )
    ]

    for level in ("44", "65", "87"):
        signature = _read_hex(FIXTURES / f"mldsa{level}_sig.hex")
        expanded = _read_hex(FIXTURES / f"mldsa{level}_pk_expanded.hex")
        verify_gas = int(measured[f"ML-DSA-{level}"]["median"])
        source = f"measured median verify gas in this repo, {verify_gas}"
        rows.append(_row(f"ML-DSA-{level} stored expanded key", signature, verify_gas, source))
        rows.append(
            _row(
                f"ML-DSA-{level} expanded key sent in calldata",
                expanded + signature,
                verify_gas,
                source,
            )
        )

    # Rebuild the compacted Falcon inputs the verifier consumes, using the
    # same fixture bytes. Compaction is a packing of coefficients, done here
    # only to price the bytes; verification itself was measured in Foundry.
    falcon_sig = _read_hex(FIXTURES / "falcon512_sig.hex")
    # The Foundry test is the authority for acceptance. For calldata we price
    # the verifier arguments: salt (40) and compacted s2 (1024), and the
    # compacted key (1024) when it is sent. Those lengths are fixed by the
    # compacted encoding, independent of the variable NIST signature length.
    salt = falcon_sig[1:41]
    # Compacted s2 and key are 32 words = 1024 bytes. We do not have the
    # compacted bytes in the fixture, so price the fixed length with the
    # salt bytes we do have and 1024-byte placeholders only after confirming
    # the length. Placeholder bytes would mis-price zero bytes. Instead,
    # emit the fixed lengths and compute gas from a Foundry dump if present.
    compact_path = FIXTURES / "falcon512_compact.json"
    if not compact_path.exists():
        raise RuntimeError(
            "missing fixtures/falcon512_compact.json; run the Foundry helper that writes compacted bytes"
        )
    compact = json.loads(compact_path.read_text(encoding="utf-8"))
    compacted_sig = bytes.fromhex(compact["salt_and_s2"].removeprefix("0x"))
    compacted_key = bytes.fromhex(compact["ntth"].removeprefix("0x"))
    if len(salt) != 40 or len(compacted_sig) != 40 + 1024 or len(compacted_key) != 1024:
        raise RuntimeError("unexpected compacted Falcon-512 lengths")
    falcon_gas = int(measured["Falcon-512"]["median"])
    falcon_source = f"measured median verify gas in this repo, {falcon_gas}"
    rows.append(_row("Falcon-512 stored compacted key", compacted_sig, falcon_gas, falcon_source))
    rows.append(
        _row(
            "Falcon-512 compacted key sent with signature",
            compacted_key + compacted_sig,
            falcon_gas,
            falcon_source,
        )
    )

    for prefix, gas_key, label in (
        ("falcon512", "Falcon-512-falcon8", "experimental ZKNOX_falcon8"),
        ("falcon1024", "Falcon-1024", "experimental ZKNOX_falcon1024"),
    ):
        packed = _packed_subring(FIXTURES / f"{prefix}_sig_subring.json")
        verify_gas = int(measured[gas_key]["median"])
        source = f"measured median verify gas in this repo, {verify_gas}; experimental and unaudited"
        rows.append(_row(f"{label} stored subring key", packed["signature"], verify_gas, source))
        rows.append(
            _row(
                f"{label} subring key sent with signature",
                packed["key"] + packed["signature"],
                verify_gas,
                source,
            )
        )

    print("ERC-4337 authorization cost model")
    print("authorization gas = EIP-2028 calldata gas + verification gas")
    print("excluded: 21000 base cost, EntryPoint, bundler, storage, rollup L1 fees")
    print()
    print(f"{'scenario':<52} {'calldata B':>10} {'calldata gas':>13} {'verify gas':>11} {'total':>10}")
    for row in rows:
        print(
            f"{row['scenario']:<52} {row['calldata_bytes']:>10} "
            f"{row['eip2028_calldata_gas']:>13} {row['verification_gas']:>11} "
            f"{row['authorization_gas']:>10}"
        )
        print(f"  verification source: {row['verification_gas_source']}")

    payload = {
        "meta": {
            "model": "calldata gas + verification gas for one signature check",
            "ecdsa_verification_gas": ECRECOVER_PRECOMPILE_GAS,
            "ecdsa_verification_gas_source": "cited ecrecover precompile cost",
            "pq_verification_gas_source": str(args.gas_json),
            "excluded": [
                "21000 gas transaction base cost",
                "ERC-4337 EntryPoint overhead",
                "bundler fees",
                "account storage reads and writes",
                "rollup L1 data fees",
                "EIP-7623 and EIP-7976 calldata floors",
            ],
        },
        "rows": rows,
    }
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print()
    print(f"wrote {args.json_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
