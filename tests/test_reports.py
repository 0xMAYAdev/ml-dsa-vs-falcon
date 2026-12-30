"""Phase 4 report, CSV, and chart generation tests."""

from __future__ import annotations

from pathlib import Path

from generate_report import build_markdown
from pqsig.charts import generate_charts
from pqsig.export import export_results

RESULTS = Path(__file__).resolve().parents[1] / "results"


def test_csv_export_writes_tables(tmp_path: Path) -> None:
    # Copy the committed JSON dumps into a temp results directory.
    for name in ("benchmark.json", "advanced_perf.json", "calldata.json"):
        source = RESULTS / name
        assert source.exists(), name
        (tmp_path / name).write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    written = export_results(tmp_path)
    names = {path.name for path in written}
    assert {"benchmark.csv", "advanced_perf.csv", "calldata.csv"} <= names
    benchmark_csv = (tmp_path / "benchmark.csv").read_text(encoding="utf-8")
    assert "ML-DSA-44" in benchmark_csv
    assert "verify" in benchmark_csv
    calldata_csv = (tmp_path / "calldata.csv").read_text(encoding="utf-8")
    assert "signature_eip7623_floor_gas_median" in calldata_csv
    assert "signature_eip7976_floor_gas_median" in calldata_csv


def test_charts_are_png_files(tmp_path: Path) -> None:
    for name in ("benchmark.json", "advanced_perf.json", "onchain_gas.json"):
        (tmp_path / name).write_text((RESULTS / name).read_text(encoding="utf-8"), encoding="utf-8")
    written = generate_charts(tmp_path, tmp_path / "charts")
    assert written
    for path in written:
        data = path.read_bytes()
        assert data.startswith(b"\x89PNG")
        assert path.stat().st_size > 1000


def test_markdown_report_mentions_schemes() -> None:
    markdown = build_markdown(RESULTS)
    assert "ML-DSA-44" in markdown
    assert "Falcon-512" in markdown
    assert "Benchmark report" in markdown
    assert "EIP-7623" in markdown
    assert "EIP-7976" in markdown
