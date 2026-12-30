#!/usr/bin/env python3
"""Map Wycheproof ML-DSA vectors onto the vendored on-chain verifiers.

A case is mapped when the public key has the FIPS 204 length, so the
published ETHDILITHIUM helper can expand it. The raw signature bytes and
the context bytes are then passed through unchanged. Wrong-length
signatures and contexts longer than 255 bytes are included: the vendored
verifiers reject those inputs by reverting.

Cases whose public key is not the FIPS length cannot be expanded into the
verifier's key format. Those cases stay unmapped.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VECTOR_DIR = ROOT / "third_party" / "wycheproof"
OUT_DIR = ROOT / "evm" / "fixtures" / "wycheproof"
INDEX = OUT_DIR / "index.json"
EXPAND = ROOT / "scripts" / "expand_mldsa.mjs"
SIZES = {
    "44": {"pk": 1312, "sig": 2420, "file": "mldsa_44_verify_test.json"},
    "65": {"pk": 1952, "sig": 3309, "file": "mldsa_65_verify_test.json"},
    "87": {"pk": 2592, "sig": 4627, "file": "mldsa_87_verify_test.json"},
}


def expand(level: str, public_key: bytes, work: Path) -> str | None:
    pk_path = work / "pk.hex"
    out_path = work / "pk_expanded.hex"
    pk_path.write_text(public_key.hex() + "\n", encoding="utf-8")
    proc = subprocess.run(
        ["node", str(EXPAND), level, str(pk_path), str(out_path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return None
    return out_path.read_text(encoding="utf-8").strip()


def main() -> int:
    work = ROOT / "evm" / "fixtures" / "_wycheproof_work"
    work.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    mapped: list[dict[str, object]] = []
    unmapped: list[dict[str, object]] = []
    expansion_cache: dict[tuple[str, bytes], str | None] = {}
    for level, sizes in SIZES.items():
        payload = json.loads((VECTOR_DIR / sizes["file"]).read_text(encoding="utf-8"))
        for group in payload["testGroups"]:
            public_key = bytes.fromhex(group["publicKey"])
            for test in group["tests"]:
                context_hex = test.get("ctx", "")
                record = {
                    "level": level,
                    "tcId": test["tcId"],
                    "expected": test["result"],
                    "comment": test.get("comment", ""),
                }
                if len(public_key) != sizes["pk"]:
                    unmapped.append(
                        {
                            **record,
                            "reason": (
                                "public key length is not the FIPS encoding; "
                                "the published expansion helper cannot produce "
                                "the verifier key format"
                            ),
                        }
                    )
                    continue
                cache_key = (level, public_key)
                if cache_key not in expansion_cache:
                    expansion_cache[cache_key] = expand(level, public_key, work)
                expanded = expansion_cache[cache_key]
                if expanded is None:
                    unmapped.append(
                        {
                            **record,
                            "reason": "published key-expansion helper rejected the public key",
                        }
                    )
                    continue
                stem = f"{level}_{test['tcId']}"
                (OUT_DIR / f"{stem}_pk.hex").write_text(expanded + "\n", encoding="utf-8")
                (OUT_DIR / f"{stem}_msg.hex").write_text(test["msg"] + "\n", encoding="utf-8")
                (OUT_DIR / f"{stem}_sig.hex").write_text(test["sig"] + "\n", encoding="utf-8")
                (OUT_DIR / f"{stem}_ctx.hex").write_text(context_hex + "\n", encoding="utf-8")
                mapped.append({**record, "stem": stem})
    INDEX.write_text(json.dumps({"mapped": mapped, "unmapped": unmapped}) + "\n", encoding="utf-8")
    print(f"mapped {len(mapped)} unmapped {len(unmapped)} wrote {INDEX}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
