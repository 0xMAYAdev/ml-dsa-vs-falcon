#!/usr/bin/env python3
"""Re-run the comparison measurements and regenerate reports.

Default mode uses the published iteration counts. ``--quick`` lowers those
counts so a smoke run finishes faster. Foundry measurements run only when
``forge`` is on PATH and ``--skip-foundry`` is not set.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(command: list[str], *, cwd: Path | None = None) -> None:
    print("+", " ".join(command), flush=True)
    subprocess.run(command, cwd=cwd or ROOT, check=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--skip-foundry", action="store_true")
    parser.add_argument("--skip-tests", action="store_true")
    args = parser.parse_args(argv)

    python = sys.executable
    results = ROOT / "results"
    results.mkdir(parents=True, exist_ok=True)

    run([python, "demo.py"])
    if not args.skip_tests:
        run([python, "-m", "pytest", "-q"])

    if args.quick:
        run(
            [
                python,
                "benchmark.py",
                "--keygen-iters",
                "8",
                "--sign-iters",
                "8",
                "--verify-iters",
                "8",
                "--warmup",
                "2",
                "--json-out",
                str(results / "benchmark.json"),
            ]
        )
        run(
            [
                python,
                "-m",
                "pqsig.advanced_perf",
                "--keygen-iters",
                "4",
                "--sign-iters",
                "4",
                "--verify-iters",
                "4",
                "--warmup",
                "1",
                "--skip-large",
                "--json-out",
                str(results / "advanced_perf.json"),
            ]
        )
        run([python, "memory.py", "--trials", "1", "--json-out", str(results / "memory.json")])
        run([python, "calldata_cost.py", "--samples", "4", "--json-out", str(results / "calldata.json")])
    else:
        run([python, "benchmark.py", "--json-out", str(results / "benchmark.json")])
        run([python, "-m", "pqsig.advanced_perf", "--json-out", str(results / "advanced_perf.json")])
        run([python, "memory.py", "--json-out", str(results / "memory.json")])
        run([python, "calldata_cost.py", "--json-out", str(results / "calldata.json")])
        run([python, "-m", "pqsig.engine", "--json-out", str(results / "engine.json")])

    foundry = shutil.which("forge")
    if foundry and not args.skip_foundry:
        run([python, "scripts/prepare_onchain_vectors.py"])
        run(["forge", "test", "--match-contract", "MLDSAVerifyTest", "-vv"], cwd=ROOT / "evm")
        env_cmd = ["forge", "test", "--match-contract", "FalconVerifyTest", "-vv"]
        print("+ FOUNDRY_PROFILE=falcon", " ".join(env_cmd), flush=True)
        subprocess.run(
            env_cmd,
            cwd=ROOT / "evm",
            check=True,
            env={**os.environ, "FOUNDRY_PROFILE": "falcon"},
        )
        samples = "1" if args.quick else "5"
        run([python, "onchain_gas.py", "--samples", samples, "--json-out", str(results / "onchain_gas.json")])
        run([python, "erc4337_cost.py", "--json-out", str(results / "erc4337_cost.json")])
    elif not args.skip_foundry:
        print("forge not found; skipped on-chain measurements")

    run([python, "generate_report.py"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
