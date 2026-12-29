"""Generate comparison charts from measured JSON results."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pqsig.export import load_json


def _pyplot():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return plt


def _save(fig: Any, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    fig.clf()
    return path


def chart_signature_sizes(benchmark: dict[str, Any], out_dir: Path) -> Path:
    plt = _pyplot()
    schemes = [row["scheme"] for row in benchmark["results"]]
    sizes = [row["measured_signature_bytes_median"] for row in benchmark["results"]]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(schemes, sizes, color="#2f5d8c")
    ax.set_ylabel("Median signature size (bytes)")
    ax.set_title("ML-DSA and Falcon signature sizes")
    ax.tick_params(axis="x", rotation=20)
    return _save(fig, out_dir / "signature_sizes.png")


def chart_verify_median(benchmark: dict[str, Any], out_dir: Path) -> Path:
    plt = _pyplot()
    schemes = [row["scheme"] for row in benchmark["results"]]
    values = [row["verify"]["median_ms"] for row in benchmark["results"]]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(schemes, values, color="#3d7a4a")
    ax.set_ylabel("Median verify time (ms)")
    ax.set_title("Verification time on the original short message")
    ax.tick_params(axis="x", rotation=20)
    return _save(fig, out_dir / "verify_median_ms.png")


def chart_keygen_median(benchmark: dict[str, Any], out_dir: Path) -> Path:
    plt = _pyplot()
    schemes = [row["scheme"] for row in benchmark["results"]]
    values = [row["keygen"]["median_ms"] for row in benchmark["results"]]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(schemes, values, color="#8c4a2f")
    ax.set_ylabel("Median keygen time (ms)")
    ax.set_title("Key generation time")
    ax.tick_params(axis="x", rotation=20)
    return _save(fig, out_dir / "keygen_median_ms.png")


def chart_message_size_verify(advanced: dict[str, Any], out_dir: Path) -> Path:
    plt = _pyplot()
    labels = list(next(iter(advanced["results"]))["messages"])
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    width = 0.15
    positions = list(range(len(labels)))
    for index, row in enumerate(advanced["results"]):
        offsets = [pos + (index - 2) * width for pos in positions]
        values = [row["messages"][label]["verify"]["median_ms"] for label in labels]
        ax.bar(offsets, values, width=width, label=row["scheme"])
    ax.set_xticks(positions)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Median verify time (ms)")
    ax.set_xlabel("Message size")
    ax.set_title("Verification time by message size")
    ax.legend(fontsize=8)
    return _save(fig, out_dir / "message_size_verify.png")


def chart_onchain_gas(onchain: dict[str, Any], out_dir: Path) -> Path:
    plt = _pyplot()
    results = onchain["results"]
    schemes = [name for name in results if name != "ECDSA-ecrecover-wrapper"]
    values = [results[name]["median"] for name in schemes]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(schemes, values, color="#5a3d8c")
    ax.set_ylabel("Median verification gas")
    ax.set_title("Measured on-chain verification gas")
    ax.tick_params(axis="x", rotation=20)
    return _save(fig, out_dir / "onchain_verify_gas.png")


def generate_charts(results_dir: Path, out_dir: Path | None = None) -> list[Path]:
    charts_dir = out_dir or (results_dir / "charts")
    written: list[Path] = []
    benchmark_path = results_dir / "benchmark.json"
    if benchmark_path.exists():
        benchmark = load_json(benchmark_path)
        written.append(chart_signature_sizes(benchmark, charts_dir))
        written.append(chart_verify_median(benchmark, charts_dir))
        written.append(chart_keygen_median(benchmark, charts_dir))
    advanced_path = results_dir / "advanced_perf.json"
    if advanced_path.exists():
        written.append(chart_message_size_verify(load_json(advanced_path), charts_dir))
    onchain_path = results_dir / "onchain_gas.json"
    if onchain_path.exists():
        written.append(chart_onchain_gas(load_json(onchain_path), charts_dir))
    return written
