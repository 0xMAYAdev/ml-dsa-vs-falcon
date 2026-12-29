"""Smoke tests for the Phase 2 benchmark engine."""

from __future__ import annotations

from pqsig.engine import run_engine
from pqsig.schemes import SCHEMES


def test_engine_timing_covers_every_scheme() -> None:
    payload = run_engine(
        keygen_iters=2,
        sign_iters=2,
        verify_iters=2,
        warmup=1,
        include_memory=False,
    )
    schemes = [row["scheme"] for row in payload["timing"]]
    assert schemes == list(SCHEMES)
    for row in payload["timing"]:
        assert row["measured_public_key_bytes"] > 0
        assert row["verify"]["median_ms"] > 0
        assert row["verify"]["throughput_ops_per_sec_from_median"] > 0
    assert payload["memory"] == []
