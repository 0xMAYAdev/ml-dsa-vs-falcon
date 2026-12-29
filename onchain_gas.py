#!/usr/bin/env python3
"""Measure EVM verification gas for liboqs signatures.

The Solidity verifiers are vendored, unmodified copies of published
contracts. This script regenerates keys and signatures with liboqs, runs
the Foundry tests, and records the gas reported by those tests.

A gas number is written only after the same test run has accepted a valid
signature and rejected a tampered one.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EVM = ROOT / "evm"

GAS_PATTERNS = {
    "ML-DSA-44": re.compile(r"mldsa44_verify_gas:\s+(\d+)"),
    "ML-DSA-65": re.compile(r"mldsa65_verify_gas:\s+(\d+)"),
    "ML-DSA-87": re.compile(r"mldsa87_verify_gas:\s+(\d+)"),
    "Falcon-512": re.compile(r"falcon512_verify_gas:\s+(\d+)"),
    "Falcon-512-falcon8": re.compile(r"falcon8_verify_gas:\s+(\d+)"),
    "Falcon-1024": re.compile(r"falcon1024_verify_gas:\s+(\d+)"),
    "ECDSA-ecrecover-wrapper": re.compile(r"ecrecover_wrapper_gas:\s+(\d+)"),
}


def _run(cmd: list[str], cwd: Path, env: dict[str, str] | None = None) -> str:
    proc = subprocess.run(cmd, cwd=cwd, env=env, check=False, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"command failed ({proc.returncode}): {' '.join(cmd)}\n{proc.stdout}\n{proc.stderr}")
    return proc.stdout + proc.stderr


def _forge_env(profile: str | None) -> dict[str, str]:
    env = os.environ.copy()
    foundry = str(Path.home() / ".foundry" / "bin")
    env["PATH"] = foundry + os.pathsep + env.get("PATH", "")
    if profile:
        env["FOUNDRY_PROFILE"] = profile
    elif "FOUNDRY_PROFILE" in env:
        del env["FOUNDRY_PROFILE"]
    return env


def measure(samples: int) -> dict[str, object]:
    results: dict[str, list[int]] = {name: [] for name in GAS_PATTERNS}
    for sample in range(samples):
        _run([sys.executable, str(ROOT / "scripts" / "prepare_onchain_vectors.py")], ROOT)
        mldsa_out = _run(
            ["forge", "test", "--match-contract", "MLDSAVerifyTest", "-vv"],
            EVM,
            _forge_env(None),
        )
        falcon_out = _run(
            ["forge", "test", "--match-contract", "FalconVerifyTest", "-vv"],
            EVM,
            _forge_env("falcon"),
        )
        falcon8_out = _run(
            ["forge", "test", "--match-contract", "Falcon8VerifyTest", "-vv"],
            EVM,
            _forge_env("falcon8"),
        )
        combined = mldsa_out + "\n" + falcon_out + "\n" + falcon8_out
        if "valid_and_tampered" not in combined or "[FAIL" in combined:
            raise RuntimeError("compatibility tests did not all pass; refusing to record gas")
        for name, pattern in GAS_PATTERNS.items():
            match = pattern.search(combined)
            if not match:
                raise RuntimeError(f"missing gas log for {name} in sample {sample}")
            results[name].append(int(match.group(1)))
        print(f"sample {sample + 1}/{samples}: " + ", ".join(f"{k}={v[-1]}" for k, v in results.items()))
    _run(
        ["forge", "test", "--match-test", "test_write_compact_fixture", "-vv"],
        EVM,
        _forge_env("falcon"),
    )

    summary = {}
    for name, values in results.items():
        summary[name] = {
            "samples": values,
            "min": min(values),
            "median": sorted(values)[len(values) // 2],
            "max": max(values),
        }
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=3)
    parser.add_argument("--json-out", type=Path, default=ROOT / "results" / "onchain_gas.json")
    args = parser.parse_args()

    summary = measure(args.samples)
    forge_version = _run(["forge", "--version"], EVM, _forge_env(None)).strip().splitlines()[0]
    payload = {
        "meta": {
            "measured_in_this_repo": True,
            "forge": forge_version,
            "samples": args.samples,
            "mldsa": {
                "verifier": "ZKNoxHQ/ETHDILITHIUM",
                "commit": "5013754f621833f1aaf7c2dd40cffb5dd363bf76",
                "contracts": ["ZKNOX_dilithium", "ZKNOX_dilithium65", "ZKNOX_dilithium87"],
                "solc": "0.8.30",
                "evm_version": "osaka",
                "via_ir": True,
                "optimizer_runs": 1000000,
                "public_key": "expanded off-chain with the published ETHDILITHIUM JS helpers; expanded key passed in calldata",
                "signature": "raw liboqs FIPS 204 signature",
                "message": "raw message bytes, empty context",
                "helper": "test/f1600_170.hex, code hash 0xc81c32521076a8d972e911488f29316721043e88b33e02914caae8432b89c20b",
                "gas_scope": "gasleft() around verify(pk, message, signature, empty context) from the Foundry test contract; includes the CALL and helper STATICCALLs; excludes the 21000 transaction base cost and calldata",
            },
            "falcon512": {
                "verifier": "ZKNoxHQ/ETHFALCON",
                "commit": "70ba38a006fd1d4b7cb916cdc6cc13b898fe02a3",
                "contract": "ZKNOX_falcon",
                "solc": "0.8.25",
                "evm_version": "cancun",
                "via_ir": False,
                "optimizer_runs": 10000,
                "public_key": "liboqs NIST key decompressed, NTT-transformed, and compacted with published ETHFALCON helpers before verify; compacted key passed in memory",
                "signature": "liboqs detached compressed signature (header 0x39) decompressed and compacted with published ETHFALCON helpers before verify",
                "hash": "NIST SHAKE256 hash-to-point, not the Keccak ETHFALCON variant",
                "gas_scope": "gasleft() around verify(message, salt, compacted s2, compacted ntth); excludes off-chain/test conversion, the 21000 base cost, and calldata",
            },
            "falcon8": {
                "verifier": "ZKNoxHQ/ETHFALCON",
                "branch": "exp/pq-verifier-gas",
                "commit": "78e591fdd04c434cd73e4a4e311fcbf8868b5819",
                "contract": "ZKNOX_falcon8",
                "solc": "0.8.30",
                "evm_version": "cancun",
                "via_ir": True,
                "optimizer_runs": 1000000,
                "public_key": "liboqs NIST Falcon-512 key converted to the published subring form with ETHFALCON replay.subring_key and pack_key",
                "signature": "liboqs detached compressed signature decompressed and compacted",
                "hash": "NIST SHAKE256 hash-to-point",
                "helper": "test/f1600_zknox.hex, code hash 0x00f497d8e04ceac8ae4430fb0b09a92b890b5bd49526c3d11510987d9c7beeab",
                "nist_compatibility": "accepted a real liboqs Falcon-512 signature and rejected a tampered signature and a wrong message",
            },
            "falcon1024": {
                "measured": True,
                "verifier": "ZKNoxHQ/ETHFALCON",
                "branch": "exp/pq-verifier-gas",
                "commit": "78e591fdd04c434cd73e4a4e311fcbf8868b5819",
                "contract": "ZKNOX_falcon1024",
                "solc": "0.8.30",
                "evm_version": "cancun",
                "via_ir": True,
                "optimizer_runs": 1000000,
                "public_key": "liboqs NIST Falcon-1024 key converted to the published subring form",
                "signature": "liboqs detached compressed signature (header 0x3a) decompressed and compacted",
                "hash": "NIST SHAKE256 hash-to-point, round-3 conventions stated by the contract",
                "nist_compatibility": "accepted a real liboqs Falcon-1024 signature and rejected a tampered signature and a wrong message",
            },
            "ecdsa": {
                "precompile_gas_cited": 3000,
                "citation": "Ethereum execution specs / Yellow Paper: ecrecover precompile costs 3000 gas",
                "wrapper_gas_note": "ecrecover_wrapper_gas is the measured cost of a Solidity call that invokes ecrecover; it is larger than the 3000 gas precompile charge",
            },
        },
        "results": summary,
    }
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {args.json_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
