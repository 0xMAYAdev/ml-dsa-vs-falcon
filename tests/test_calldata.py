"""Exact EIP-2028 calldata arithmetic."""

from pqsig.calldata import calldata_gas, describe_bytes, eip7623_floor_gas, eip7976_floor_gas
from pqsig.stats import percentile_nearest_rank, summarize_timings


def test_calldata_gas_counts_zero_and_nonzero_bytes() -> None:
    assert calldata_gas(b"") == 0
    assert calldata_gas(b"\x00") == 4
    assert calldata_gas(b"\x01") == 16
    assert calldata_gas(b"\x00\x01\x00\xff") == 4 + 16 + 4 + 16


def test_describe_bytes_reports_counts() -> None:
    row = describe_bytes(b"\x00\x02\x00")
    assert row == {
        "length_bytes": 3,
        "zero_bytes": 2,
        "nonzero_bytes": 1,
        "eip2028_calldata_gas": 24,
        "eip7623_floor_gas": 60,
        "eip7976_floor_gas": 192,
    }
    assert eip7623_floor_gas(b"\x00\x02\x00") == 10 * (2 + 4 * 1)
    assert eip7976_floor_gas(b"\x00\x02\x00") == 64 * 3


def test_nearest_rank_percentiles() -> None:
    samples = [1.0, 2.0, 3.0, 4.0, 100.0]
    assert percentile_nearest_rank(samples, 50) == 3.0
    assert percentile_nearest_rank(samples, 95) == 100.0
    summary = summarize_timings(samples)
    assert summary["median_ms"] == 3.0
    assert summary["throughput_ops_per_sec_from_median"] == 1000.0 / 3.0
