#!/usr/bin/env python3
"""Generate a static comparison page from results JSON.

The page has no third-party JavaScript. Column headers sort the table, and
the filter box hides rows that do not contain the typed text.
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _rows(results_dir: Path) -> list[dict[str, object]]:
    benchmark = json.loads((results_dir / "benchmark.json").read_text(encoding="utf-8"))
    gas_path = results_dir / "onchain_gas.json"
    gas = json.loads(gas_path.read_text(encoding="utf-8"))["results"] if gas_path.exists() else {}
    rows = []
    for result in benchmark["results"]:
        scheme = result["scheme"]
        gas_row = gas.get(scheme, {})
        rows.append(
            {
                "scheme": scheme,
                "nist_level": result["claimed_nist_level"],
                "public_key_bytes": result["measured_public_key_bytes"],
                "secret_key_bytes": result["measured_secret_key_bytes"],
                "signature_median_bytes": result["measured_signature_bytes_median"],
                "keygen_median_ms": result["keygen"]["median_ms"],
                "sign_median_ms": result["sign"]["median_ms"],
                "verify_median_ms": result["verify"]["median_ms"],
                "verify_gas_median": gas_row.get("median", ""),
            }
        )
    return rows


def render(results_dir: Path) -> str:
    rows = _rows(results_dir)
    headers = list(rows[0].keys()) if rows else []
    head = "".join(f'<th data-key="{html.escape(name)}">{html.escape(name)}</th>' for name in headers)
    body = []
    for row in rows:
        cells = "".join(f"<td>{html.escape(str(row[name]))}</td>" for name in headers)
        body.append(f"<tr>{cells}</tr>")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>ML-DSA vs Falcon</title>
  <style>
    body {{ font-family: sans-serif; margin: 2rem; color: #1b1b1b; }}
    table {{ border-collapse: collapse; width: 100%; }}
    th, td {{ border: 1px solid #ccc; padding: 0.4rem 0.6rem; text-align: left; }}
    th {{ cursor: pointer; background: #f4f4f4; }}
    input {{ margin: 1rem 0; padding: 0.4rem; width: 20rem; }}
  </style>
</head>
<body>
  <h1>ML-DSA vs Falcon</h1>
  <p>Generated from <code>results/benchmark.json</code> and <code>results/onchain_gas.json</code>. Timings are medians from one recorded run on the machine named in that JSON. They are not portable constants.</p>
  <label>Filter <input id="filter" type="search" placeholder="scheme or value"></label>
  <table id="comparison">
    <thead><tr>{head}</tr></thead>
    <tbody>
      {"".join(body)}
    </tbody>
  </table>
  <script>
    const table = document.getElementById("comparison");
    const filter = document.getElementById("filter");
    filter.addEventListener("input", () => {{
      const needle = filter.value.toLowerCase();
      for (const row of table.tBodies[0].rows) {{
        row.hidden = needle !== "" && !row.textContent.toLowerCase().includes(needle);
      }}
    }});
    for (const header of table.tHead.rows[0].cells) {{
      header.addEventListener("click", () => {{
        const index = header.cellIndex;
        const rows = Array.from(table.tBodies[0].rows);
        const numeric = rows.every((row) => row.cells[index].textContent.trim() === "" || !Number.isNaN(Number(row.cells[index].textContent)));
        const direction = header.dataset.direction === "asc" ? "desc" : "asc";
        header.dataset.direction = direction;
        rows.sort((left, right) => {{
          const a = left.cells[index].textContent;
          const b = right.cells[index].textContent;
          const cmp = numeric ? Number(a) - Number(b) : a.localeCompare(b);
          return direction === "asc" ? cmp : -cmp;
        }});
        for (const row of rows) table.tBodies[0].appendChild(row);
      }});
    }}
  </script>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=ROOT / "results")
    parser.add_argument("--out", type=Path, default=ROOT / "docs" / "index.html")
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(render(args.results), encoding="utf-8")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
