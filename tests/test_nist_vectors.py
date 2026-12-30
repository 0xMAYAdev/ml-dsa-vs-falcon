"""NIST ACVP and Falcon KAT result checks."""

from __future__ import annotations

import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[1] / "results"


def test_acvp_recorded_counts_have_no_disagreements() -> None:
    payload = json.loads((RESULTS / "nist_acvp_mldsa.json").read_text(encoding="utf-8"))
    for name in ("sigver_public", "sigver_internal", "keygen", "siggen_deterministic"):
        block = payload[name]
        assert block["checked"] > 0
        assert block["matched"] == block["checked"]
        assert block["disagreements"] == []
    assert payload["sigver_public"]["checked"] == 45
    assert payload["keygen"]["checked"] == 75
    assert payload["siggen_deterministic"]["checked"] == 180
    assert payload["siggen_deterministic"]["hedged_groups_skipped"] == 180


def test_falcon_kat_records_rejections_without_claiming_a_pass() -> None:
    payload = json.loads((RESULTS / "falcon_kat.json").read_text(encoding="utf-8"))
    for row in payload["results"]:
        assert row["records"] == 100
        assert row["verified"] + row["rejected"] == 100
        assert row["verified"] == 0
        assert row["rejected"] == 100
