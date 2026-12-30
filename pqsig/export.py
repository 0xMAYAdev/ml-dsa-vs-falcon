"""Export measured JSON results to CSV tables."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Iterable


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_csv(path: Path, fieldnames: list[str], rows: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def benchmark_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for result in payload["results"]:
        for operation in ("keygen", "sign", "verify"):
            stats = result[operation]
            rows.append(
                {
                    "scheme": result["scheme"],
                    "operation": operation,
                    "public_key_bytes": result["measured_public_key_bytes"],
                    "secret_key_bytes": result["measured_secret_key_bytes"],
                    "signature_bytes_median": result["measured_signature_bytes_median"],
                    "mean_ms": stats["mean_ms"],
                    "stdev_ms": stats.get("stdev_ms", ""),
                    "median_ms": stats["median_ms"],
                    "p50_ms": stats["p50_ms"],
                    "p95_ms": stats["p95_ms"],
                    "p99_ms": stats["p99_ms"],
                    "ops_per_sec_from_median": stats["throughput_ops_per_sec_from_median"],
                }
            )
    return rows


def advanced_perf_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for result in payload["results"]:
        keygen = result["keygen"]
        rows.append(
            {
                "scheme": result["scheme"],
                "message_label": "n/a",
                "message_bytes": "",
                "operation": "keygen",
                "mean_ms": keygen["mean_ms"],
                "stdev_ms": keygen["stdev_ms"],
                "median_ms": keygen["median_ms"],
                "p95_ms": keygen["p95_ms"],
                "p99_ms": keygen["p99_ms"],
                "ops_per_sec_from_median": keygen["throughput_ops_per_sec_from_median"],
            }
        )
        for label, block in result["messages"].items():
            for operation in ("sign", "verify"):
                stats = block[operation]
                rows.append(
                    {
                        "scheme": result["scheme"],
                        "message_label": label,
                        "message_bytes": block["message_bytes"],
                        "operation": operation,
                        "mean_ms": stats["mean_ms"],
                        "stdev_ms": stats["stdev_ms"],
                        "median_ms": stats["median_ms"],
                        "p95_ms": stats["p95_ms"],
                        "p99_ms": stats["p99_ms"],
                        "ops_per_sec_from_median": stats["throughput_ops_per_sec_from_median"],
                    }
                )
    return rows


def calldata_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for result in payload["results"]:
        public_key = result["public_key"]
        rows.append(
            {
                "scheme": result["scheme"],
                "public_key_bytes": public_key["length_bytes"],
                "public_key_eip2028_gas": public_key["eip2028_calldata_gas"],
                "public_key_eip7623_floor_gas": public_key["eip7623_floor_gas"],
                "public_key_eip7976_floor_gas": public_key["eip7976_floor_gas"],
                "signature_bytes_median": result["signature_length_bytes"]["median"],
                "signature_eip2028_gas_median": result["signature_eip2028_calldata_gas"]["median"],
                "signature_eip7623_floor_gas_median": result["signature_eip7623_floor_gas"]["median"],
                "signature_eip7976_floor_gas_median": result["signature_eip7976_floor_gas"]["median"],
                "public_key_plus_signature_eip2028_gas_median": result[
                    "public_key_plus_signature_eip2028_calldata_gas"
                ]["median"],
                "public_key_plus_signature_eip7623_floor_gas_median": result[
                    "public_key_plus_signature_eip7623_floor_gas"
                ]["median"],
                "public_key_plus_signature_eip7976_floor_gas_median": result[
                    "public_key_plus_signature_eip7976_floor_gas"
                ]["median"],
            }
        )
    return rows


BENCHMARK_FIELDS = [
    "scheme",
    "operation",
    "public_key_bytes",
    "secret_key_bytes",
    "signature_bytes_median",
    "mean_ms",
    "stdev_ms",
    "median_ms",
    "p50_ms",
    "p95_ms",
    "p99_ms",
    "ops_per_sec_from_median",
]
ADVANCED_FIELDS = [
    "scheme",
    "message_label",
    "message_bytes",
    "operation",
    "mean_ms",
    "stdev_ms",
    "median_ms",
    "p95_ms",
    "p99_ms",
    "ops_per_sec_from_median",
]
CALLDATA_FIELDS = [
    "scheme",
    "public_key_bytes",
    "public_key_eip2028_gas",
    "public_key_eip7623_floor_gas",
    "public_key_eip7976_floor_gas",
    "signature_bytes_median",
    "signature_eip2028_gas_median",
    "signature_eip7623_floor_gas_median",
    "signature_eip7976_floor_gas_median",
    "public_key_plus_signature_eip2028_gas_median",
    "public_key_plus_signature_eip7623_floor_gas_median",
    "public_key_plus_signature_eip7976_floor_gas_median",
]


def export_results(results_dir: Path) -> list[Path]:
    written: list[Path] = []
    mapping = [
        ("benchmark.json", "benchmark.csv", BENCHMARK_FIELDS, benchmark_rows),
        ("advanced_perf.json", "advanced_perf.csv", ADVANCED_FIELDS, advanced_perf_rows),
        ("calldata.json", "calldata.csv", CALLDATA_FIELDS, calldata_rows),
    ]
    for source_name, dest_name, fields, builder in mapping:
        source = results_dir / source_name
        if not source.exists():
            continue
        dest = results_dir / dest_name
        write_csv(dest, fields, builder(load_json(source)))
        written.append(dest)
    return written
