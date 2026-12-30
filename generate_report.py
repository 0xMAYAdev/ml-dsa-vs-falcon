#!/usr/bin/env python3
"""Generate CSV exports, comparison charts, and a Markdown benchmark report."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from pqsig.charts import generate_charts
from pqsig.export import export_results, load_json

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"


def _fmt(value: object, digits: int = 3) -> str:
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def build_markdown(results_dir: Path) -> str:
    lines = [
        "# Benchmark report",
        "",
        "This report is generated from the JSON dumps in `results/`.",
        "Re-run `python generate_report.py` after a new measurement.",
        "The numbers belong to the machine and library versions recorded in",
        "those dumps. They are not portable constants.",
        "",
    ]

    benchmark_path = results_dir / "benchmark.json"
    if benchmark_path.exists():
        payload = load_json(benchmark_path)
        meta = payload["meta"]
        lines.extend(
            [
                "## Original timing benchmark",
                "",
                f"- liboqs: {meta.get('liboqs')}",
                f"- Python: {meta.get('python')}",
                f"- platform: {meta.get('platform')}",
                f"- message bytes: {meta.get('message_bytes')}",
                "",
                "| Scheme | Public key | Signature median | Keygen median ms | Sign median ms | Verify median ms |",
                "| --- | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for row in payload["results"]:
            lines.append(
                "| {scheme} | {pk} | {sig} | {keygen} | {sign} | {verify} |".format(
                    scheme=row["scheme"],
                    pk=row["measured_public_key_bytes"],
                    sig=_fmt(row["measured_signature_bytes_median"], 1),
                    keygen=_fmt(row["keygen"]["median_ms"]),
                    sign=_fmt(row["sign"]["median_ms"]),
                    verify=_fmt(row["verify"]["median_ms"]),
                )
            )
        lines.append("")

    advanced_path = results_dir / "advanced_perf.json"
    if advanced_path.exists():
        payload = load_json(advanced_path)
        meta = payload["meta"]
        lines.extend(
            [
                "## Message-size performance",
                "",
                f"- CPU: {meta.get('cpu_model')}",
                f"- logical CPUs: {meta.get('cpu_count_logical')}",
                f"- liboqs: {meta.get('liboqs')}",
                f"- Python: {meta.get('python')}",
                "",
                "| Scheme | Message | Sign median ms | Sign stdev ms | Verify median ms | Verify stdev ms |",
                "| --- | --- | ---: | ---: | ---: | ---: |",
            ]
        )
        for row in payload["results"]:
            for label, block in row["messages"].items():
                lines.append(
                    "| {scheme} | {label} ({nbytes} B) | {sign} | {sign_sd} | {verify} | {verify_sd} |".format(
                        scheme=row["scheme"],
                        label=label,
                        nbytes=block["message_bytes"],
                        sign=_fmt(block["sign"]["median_ms"]),
                        sign_sd=_fmt(block["sign"]["stdev_ms"]),
                        verify=_fmt(block["verify"]["median_ms"]),
                        verify_sd=_fmt(block["verify"]["stdev_ms"]),
                    )
                )
        lines.append("")

    calldata_path = results_dir / "calldata.json"
    if calldata_path.exists():
        payload = load_json(calldata_path)
        lines.extend(
            [
                "## Calldata prices",
                "",
                "EIP-2028 is the classic 4 / 16 rule. EIP-7623 is the 10 / 40 floor,",
                "live on mainnet since Pectra. EIP-7976 is the 64 gas/byte floor,",
                "live on Sepolia and Hoodi and scheduled for mainnet on 26 January 2027.",
                "",
                "| Scheme | Public key bytes | Signature bytes median | Sig EIP-2028 | Sig EIP-7623 floor | Sig EIP-7976 floor | PK+sig EIP-2028 | PK+sig EIP-7623 floor | PK+sig EIP-7976 floor |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for row in payload["results"]:
            lines.append(
                "| {scheme} | {pk} | {sig} | {sig_2028} | {sig_7623} | {sig_7976} | {both_2028} | {both_7623} | {both_7976} |".format(
                    scheme=row["scheme"],
                    pk=row["public_key"]["length_bytes"],
                    sig=_fmt(row["signature_length_bytes"]["median"], 1),
                    sig_2028=_fmt(row["signature_eip2028_calldata_gas"]["median"], 1),
                    sig_7623=_fmt(row["signature_eip7623_floor_gas"]["median"], 1),
                    sig_7976=_fmt(row["signature_eip7976_floor_gas"]["median"], 1),
                    both_2028=_fmt(row["public_key_plus_signature_eip2028_calldata_gas"]["median"], 1),
                    both_7623=_fmt(row["public_key_plus_signature_eip7623_floor_gas"]["median"], 1),
                    both_7976=_fmt(row["public_key_plus_signature_eip7976_floor_gas"]["median"], 1),
                )
            )
        lines.append("")

    onchain_path = results_dir / "onchain_gas.json"
    if onchain_path.exists():
        payload = load_json(onchain_path)
        lines.extend(["## Measured on-chain verification gas", ""])
        results = payload.get("results", payload)
        if isinstance(results, dict):
            lines.extend(
                [
                    "| Scheme | Median gas | Min | Max |",
                    "| --- | ---: | ---: | ---: |",
                ]
            )
            for name, block in results.items():
                if isinstance(block, dict) and "median" in block:
                    lines.append(
                        f"| {name} | {block['median']} | {block.get('min', '')} | {block.get('max', '')} |"
                    )
        falcon1024 = payload.get("meta", {}).get("falcon1024", {})
        if isinstance(falcon1024, dict) and falcon1024.get("measured") is False:
            lines.append("")
            lines.append(f"Falcon-1024 was not measured. {falcon1024.get('reason', '')}")
        lines.append("")

    charts_dir = results_dir / "charts"
    chart_files = sorted(charts_dir.glob("*.png")) if charts_dir.exists() else []
    if chart_files:
        lines.extend(["## Charts", ""])
        for chart in chart_files:
            lines.append(f"![{chart.stem}](charts/{chart.name})")
            lines.append("")

    lines.extend(
        [
            "## Reproduce",
            "",
            "```bash",
            "python scripts/reproduce_all.py",
            "```",
            "",
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, default=RESULTS)
    parser.add_argument(
        "--markdown-out",
        type=Path,
        default=RESULTS / "BENCHMARK_REPORT.md",
    )
    args = parser.parse_args(argv)

    written = export_results(args.results_dir)
    charts = generate_charts(args.results_dir)
    markdown = build_markdown(args.results_dir)
    args.markdown_out.parent.mkdir(parents=True, exist_ok=True)
    args.markdown_out.write_text(markdown, encoding="utf-8")
    for path in written + charts:
        print(f"wrote {path}")
    print(f"wrote {args.markdown_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
