"""Export measured JSON results to CSV tables."""

from __future__ import annotations

import csv
import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any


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
                    "ci95_low_ms": stats.get("ci95_low_ms", ""),
                    "ci95_high_ms": stats.get("ci95_high_ms", ""),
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
    "ci95_low_ms",
    "ci95_high_ms",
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


def multirun_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for result in payload["results"]:
        for operation in ("keygen", "sign", "verify"):
            series = result[operation]["median_ms_across_runs"]
            rows.append(
                {
                    "scheme": result["scheme"],
                    "operation": operation,
                    "runs": series["n"],
                    "mean_of_medians_ms": series["mean"],
                    "stdev_of_medians_ms": series["stdev"],
                    "median_of_medians_ms": series["median"],
                    "ci95_low_ms": series["ci95_low"],
                    "ci95_high_ms": series["ci95_high"],
                    "relative_stdev": series["relative_stdev"],
                    "per_run_median_ms": " ".join(f"{value:.6f}" for value in result[operation]["per_run_median_ms"]),
                }
            )
    return rows


def memory_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for result in payload["results"]:
        rows.append(
            {
                "scheme": result["scheme"],
                "operation": result["operation"],
                "baseline_ru_maxrss_bytes_median": result["baseline_ru_maxrss_bytes_median"],
                "operation_ru_maxrss_bytes_median": result["operation_ru_maxrss_bytes_median"],
                "ru_maxrss_delta_bytes_median": result["ru_maxrss_delta_bytes_median"],
                "tracemalloc_peak_bytes_median": result["tracemalloc_peak_bytes_median"],
            }
        )
    return rows


def onchain_gas_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for scheme, result in payload["results"].items():
        rows.append(
            {
                "scheme": scheme,
                "samples": " ".join(str(value) for value in result["samples"]),
                "min": result["min"],
                "median": result["median"],
                "max": result["max"],
            }
        )
    return rows


def erc4337_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for result in payload["rows"]:
        rows.append(
            {
                "scenario": result["scenario"],
                "calldata_bytes": result["calldata_bytes"],
                "eip2028_calldata_gas": result["eip2028_calldata_gas"],
                "verification_gas": result["verification_gas"],
                "authorization_gas": result["authorization_gas"],
            }
        )
    return rows


def wycheproof_mldsa_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for result in payload["results"]:
        rows.append(
            {
                "scheme": result["scheme"],
                "tests": result["tests"],
                "passed": result["passed"],
                "failed": result["failed"],
            }
        )
    return rows


def wycheproof_onchain_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "mapped": payload["mapped"],
            "unmapped": payload["unmapped"],
            "disagreement_count": payload["disagreement_count"],
        }
    ]


def falcon_padded_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for result in payload["results"]:
        for operation in ("keygen", "sign", "verify"):
            stats = result[operation]
            rows.append(
                {
                    "scheme": result["scheme"],
                    "operation": operation,
                    "signature_bytes_median": result["measured_signature_bytes_median"],
                    "mean_ms": stats["mean_ms"],
                    "median_ms": stats["median_ms"],
                    "p95_ms": stats["p95_ms"],
                    "stdev_ms": stats["stdev_ms"],
                    "ci95_low_ms": stats.get("ci95_low_ms", ""),
                    "ci95_high_ms": stats.get("ci95_high_ms", ""),
                }
            )
    return rows


MULTIRUN_FIELDS = [
    "scheme",
    "operation",
    "runs",
    "mean_of_medians_ms",
    "stdev_of_medians_ms",
    "median_of_medians_ms",
    "ci95_low_ms",
    "ci95_high_ms",
    "relative_stdev",
    "per_run_median_ms",
]
MEMORY_FIELDS = [
    "scheme",
    "operation",
    "baseline_ru_maxrss_bytes_median",
    "operation_ru_maxrss_bytes_median",
    "ru_maxrss_delta_bytes_median",
    "tracemalloc_peak_bytes_median",
]
ONCHAIN_FIELDS = ["scheme", "samples", "min", "median", "max"]
ERC4337_FIELDS = [
    "scenario",
    "calldata_bytes",
    "eip2028_calldata_gas",
    "verification_gas",
    "authorization_gas",
]
WYCHEPROOF_MLDSA_FIELDS = ["scheme", "tests", "passed", "failed"]
WYCHEPROOF_ONCHAIN_FIELDS = ["mapped", "unmapped", "disagreement_count"]
FALCON_PADDED_FIELDS = [
    "scheme",
    "operation",
    "signature_bytes_median",
    "mean_ms",
    "median_ms",
    "p95_ms",
    "stdev_ms",
    "ci95_low_ms",
    "ci95_high_ms",
]


def export_results(results_dir: Path) -> list[Path]:
    written: list[Path] = []
    mapping = [
        ("benchmark.json", "benchmark.csv", BENCHMARK_FIELDS, benchmark_rows),
        ("benchmark_multirun.json", "benchmark_multirun.csv", MULTIRUN_FIELDS, multirun_rows),
        ("advanced_perf.json", "advanced_perf.csv", ADVANCED_FIELDS, advanced_perf_rows),
        ("memory.json", "memory.csv", MEMORY_FIELDS, memory_rows),
        ("calldata.json", "calldata.csv", CALLDATA_FIELDS, calldata_rows),
        ("onchain_gas.json", "onchain_gas.csv", ONCHAIN_FIELDS, onchain_gas_rows),
        ("erc4337_cost.json", "erc4337_cost.csv", ERC4337_FIELDS, erc4337_rows),
        ("wycheproof_mldsa.json", "wycheproof_mldsa.csv", WYCHEPROOF_MLDSA_FIELDS, wycheproof_mldsa_rows),
        ("wycheproof_onchain.json", "wycheproof_onchain.csv", WYCHEPROOF_ONCHAIN_FIELDS, wycheproof_onchain_rows),
        ("falcon_padded.json", "falcon_padded.csv", FALCON_PADDED_FIELDS, falcon_padded_rows),
    ]
    for source_name, dest_name, fields, builder in mapping:
        source = results_dir / source_name
        if not source.exists():
            continue
        dest = results_dir / dest_name
        write_csv(dest, fields, builder(load_json(source)))
        written.append(dest)
    return written
