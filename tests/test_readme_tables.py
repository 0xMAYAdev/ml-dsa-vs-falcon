"""Every numeric README table cell that comes from a results dump must match it."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")


def _tables() -> list[list[list[str]]]:
    tables: list[list[list[str]]] = []
    current: list[list[str]] = []
    for line in README.splitlines():
        if line.startswith("|"):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if all(set(cell) <= {"-", ":"} for cell in cells):
                continue
            current.append(cells)
        elif current:
            tables.append(current)
            current = []
    if current:
        tables.append(current)
    return tables


def _table_with_header(first_cell: str, marker: str | None = None) -> list[list[str]]:
    for table in _tables():
        if not table or table[0][0] != first_cell:
            continue
        if marker is None or marker in table[0]:
            return table[1:]
    raise AssertionError(f"missing README table starting with {first_cell!r}")


def _number(cell: str) -> float:
    cleaned = cell.replace(",", "").replace("`", "")
    match = re.search(r"-?\d+(?:\.\d+)?", cleaned)
    if match is None:
        raise AssertionError(f"no number in {cell!r}")
    return float(match.group(0))


def test_readme_size_table_matches_benchmark_json() -> None:
    benchmark = json.loads((ROOT / "results" / "benchmark.json").read_text(encoding="utf-8"))
    rows = _table_with_header("Scheme", "NIST level")
    assert len(rows) == len(benchmark["results"])
    for cells, row in zip(rows, benchmark["results"], strict=True):
        assert cells[0] == row["scheme"]
        assert _number(cells[1]) == row["claimed_nist_level"]
        assert _number(cells[2]) == row["measured_public_key_bytes"]
        assert _number(cells[3]) == row["measured_secret_key_bytes"]
        assert _number(cells[4]) == row["measured_signature_bytes_min"]
        assert _number(cells[5]) == row["measured_signature_bytes_max"]
        assert _number(cells[6]) == row["measured_signature_bytes_mean"]
        assert _number(cells[7]) == row["measured_signature_bytes_median"]
        assert _number(cells[8]) == row["library_max_signature_bytes"]


def test_readme_performance_table_matches_benchmark_json() -> None:
    benchmark = json.loads((ROOT / "results" / "benchmark.json").read_text(encoding="utf-8"))
    rows = _table_with_header("Scheme", "Mean ms")
    expected = []
    for row in benchmark["results"]:
        for operation in ("keygen", "sign", "verify"):
            expected.append((row["scheme"], operation, row[operation]))
    perf_rows = [cells for cells in rows if cells[1] in {"keygen", "sign", "verify"} and "." in cells[2]]
    assert len(perf_rows) == len(expected)
    for cells, (scheme, operation, stats) in zip(perf_rows, expected, strict=True):
        assert cells[0] == scheme
        assert cells[1] == operation
        assert _number(cells[2]) == round(stats["mean_ms"], 3)
        assert _number(cells[3]) == round(stats["median_ms"], 3)
        assert _number(cells[4]) == round(stats["p50_ms"], 3)
        assert _number(cells[5]) == round(stats["p95_ms"], 3)
        assert _number(cells[6]) == round(stats["p99_ms"], 3)
        assert _number(cells[7]) == round(stats["throughput_ops_per_sec_from_mean"], 1)
        assert _number(cells[8]) == round(stats["throughput_ops_per_sec_from_median"], 1)


def test_readme_memory_table_matches_memory_json() -> None:
    memory = json.loads((ROOT / "results" / "memory.json").read_text(encoding="utf-8"))
    rows = [
        cells
        for cells in _table_with_header("Scheme", "tracemalloc peak (bytes)")
        if cells[1] in {"keygen", "sign", "verify"} and "." not in cells[2]
    ]
    assert len(rows) == len(memory["results"])
    for cells, row in zip(rows, memory["results"], strict=True):
        assert cells[0] == row["scheme"]
        assert cells[1] == row["operation"]
        assert _number(cells[2]) == row["tracemalloc_peak_bytes_median"]
        assert _number(cells[3]) == row["baseline_ru_maxrss_bytes_median"]
        assert _number(cells[4]) == row["operation_ru_maxrss_bytes_median"]
        assert _number(cells[5]) == row["ru_maxrss_delta_bytes_median"]


def test_readme_onchain_gas_table_matches_json() -> None:
    gas = json.loads((ROOT / "results" / "onchain_gas.json").read_text(encoding="utf-8"))["results"]
    rows = _table_with_header("Scheme", "Verifier")
    mapping = [
        "ML-DSA-44",
        "ML-DSA-65",
        "ML-DSA-87",
        "Falcon-512",
        "Falcon-512-falcon8",
        "Falcon-1024",
    ]
    assert len(rows) == len(mapping)
    for cells, key in zip(rows, mapping, strict=True):
        assert _number(cells[6]) == gas[key]["median"]
        assert _number(cells[7]) == gas[key]["min"]
        assert _number(cells[8]) == gas[key]["max"]


def test_readme_erc4337_table_matches_json_and_csv() -> None:
    payload = json.loads((ROOT / "results" / "erc4337_cost.json").read_text(encoding="utf-8"))
    csv_rows = (ROOT / "results" / "erc4337_cost.csv").read_text(encoding="utf-8").splitlines()[1:]
    rows = _table_with_header("Scenario", "Calldata bytes")
    assert len(rows) == len(payload["rows"]) == len(csv_rows)
    for cells, row, csv_line in zip(rows, payload["rows"], csv_rows, strict=True):
        assert _number(cells[1]) == row["calldata_bytes"]
        assert _number(cells[2]) == row["eip2028_calldata_gas"]
        assert _number(cells[3]) == row["verification_gas"]
        assert _number(cells[5]) == row["authorization_gas"]
        assert row["authorization_gas"] == row["eip2028_calldata_gas"] + row["verification_gas"]
        assert str(row["authorization_gas"]) in csv_line
        assert str(row["verification_gas"]) in csv_line


def test_html_comparison_page_matches_benchmark_and_gas() -> None:
    benchmark = json.loads((ROOT / "results" / "benchmark.json").read_text(encoding="utf-8"))
    gas = json.loads((ROOT / "results" / "onchain_gas.json").read_text(encoding="utf-8"))["results"]
    html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    for row in benchmark["results"]:
        scheme = row["scheme"]
        gas_key = scheme
        assert f"<td>{scheme}</td>" in html
        assert f"<td>{row['verify']['median_ms']}</td>" in html
        assert f"<td>{gas[gas_key]['median']}</td>" in html
