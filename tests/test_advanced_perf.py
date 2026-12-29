"""Smoke tests for Phase 3 advanced performance measurements."""

from __future__ import annotations

from pqsig.advanced_perf import MESSAGE_SIZES, run_advanced_perf
from pqsig.machine import collect_machine_metadata
from pqsig.schemes import SCHEMES


def test_machine_metadata_has_required_fields() -> None:
    meta = collect_machine_metadata()
    for key in (
        "cpu_model",
        "cpu_count_logical",
        "os",
        "python",
        "liboqs",
        "liboqs_python",
        "platform",
    ):
        assert meta[key]


def test_advanced_perf_covers_schemes_and_message_sizes() -> None:
    payload = run_advanced_perf(
        keygen_iters=2,
        sign_iters=2,
        verify_iters=2,
        warmup=1,
        message_sizes={"small": MESSAGE_SIZES["small"], "medium": 64},
    )
    schemes = [row["scheme"] for row in payload["results"]]
    assert schemes == list(SCHEMES)
    assert payload["meta"]["cpu_model"]
    assert payload["meta"]["liboqs"]
    for row in payload["results"]:
        assert row["keygen"]["median_ms"] > 0
        assert row["keygen"]["stdev_ms"] >= 0
        assert set(row["messages"]) == {"small", "medium"}
        for block in row["messages"].values():
            for op in ("sign", "verify"):
                stats = block[op]
                assert stats["mean_ms"] > 0
                assert stats["median_ms"] > 0
                assert stats["p95_ms"] > 0
                assert "stdev_ms" in stats
