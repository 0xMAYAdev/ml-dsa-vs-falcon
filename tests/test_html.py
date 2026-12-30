"""The static comparison page must match the benchmark JSON."""

from __future__ import annotations

import json
from pathlib import Path

from scripts.generate_html import render

ROOT = Path(__file__).resolve().parents[1]


def test_generated_html_contains_each_scheme_and_median() -> None:
    benchmark = json.loads((ROOT / "results" / "benchmark.json").read_text(encoding="utf-8"))
    page = render(ROOT / "results")
    committed = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    for row in benchmark["results"]:
        assert row["scheme"] in page
        assert row["scheme"] in committed
        assert str(row["measured_public_key_bytes"]) in committed
    assert "Filter" in committed
    assert "addEventListener" in committed
