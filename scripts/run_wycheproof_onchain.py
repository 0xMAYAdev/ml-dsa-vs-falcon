#!/usr/bin/env python3
"""Run mapped Wycheproof ML-DSA vectors against the vendored on-chain verifiers."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "evm" / "fixtures" / "wycheproof" / "index.json"
EVM = ROOT / "evm"


def main() -> int:
    if not INDEX.exists():
        subprocess.run([sys.executable, str(ROOT / "scripts" / "prepare_wycheproof_onchain.py")], check=True)
    payload = json.loads(INDEX.read_text(encoding="utf-8"))
    env_base = os.environ.copy()
    foundry = str(Path.home() / ".foundry" / "bin")
    env_base["PATH"] = foundry + os.pathsep + env_base.get("PATH", "")
    disagreements: list[dict[str, object]] = []
    mapped = payload["mapped"]
    for index, case in enumerate(mapped, start=1):
        env = env_base.copy()
        env["WYCHEPROOF_STEM"] = str(case["stem"])
        env["WYCHEPROOF_LEVEL"] = str(case["level"])
        env["WYCHEPROOF_EXPECT_VALID"] = "true" if case["expected"] == "valid" else "false"
        proc = subprocess.run(
            ["forge", "test", "--match-test", "test_one_mapped_wycheproof_vector", "-q"],
            cwd=EVM,
            env=env,
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            disagreements.append(
                {
                    "level": case["level"],
                    "tcId": case["tcId"],
                    "expected": case["expected"],
                    "comment": case.get("comment", ""),
                }
            )
        if index % 50 == 0 or index == len(mapped):
            print(f"checked {index}/{len(mapped)} disagreements {len(disagreements)}", flush=True)
    summary = {
        "mapped": len(mapped),
        "unmapped": len(payload["unmapped"]),
        "unmapped_note": (
            f"{len(payload['unmapped'])} cases were not mapped because the "
            "public key length is not the FIPS encoding the expansion helper accepts."
        ),
        "unmapped_reasons": payload["unmapped"],
        "disagreement_count": len(disagreements),
        "disagreements": disagreements,
        "falcon_vectors": "Wycheproof has no Falcon verify vectors",
    }
    out = ROOT / "results" / "wycheproof_onchain.json"
    out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out}")
    return 1 if disagreements else 0


if __name__ == "__main__":
    sys.exit(main())
