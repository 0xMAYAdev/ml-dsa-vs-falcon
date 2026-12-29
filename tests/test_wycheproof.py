"""Wycheproof ML-DSA verify vectors against liboqs."""

from __future__ import annotations

import json
from pathlib import Path

from scripts.run_wycheproof_mldsa import SCHEMES, run_scheme

RESULTS = Path(__file__).resolve().parents[1] / "results" / "wycheproof_mldsa.json"


def test_wycheproof_mldsa_matches_liboqs() -> None:
    for scheme, path in SCHEMES.items():
        row = run_scheme(scheme, path)
        assert row["failed"] == 0, f"{scheme} disagreed on {row['failed']} Wycheproof vectors"
        assert row["passed"] == row["tests"]


def test_committed_wycheproof_summary_has_no_disagreements() -> None:
    payload = json.loads(RESULTS.read_text(encoding="utf-8"))
    assert payload["meta"]["falcon_vectors"].startswith("Wycheproof has no Falcon")
    for row in payload["results"]:
        assert row["failed"] == 0
