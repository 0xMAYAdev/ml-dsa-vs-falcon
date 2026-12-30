"""README headline numbers must match the committed result dumps."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")


def test_readme_signature_and_timing_headlines_match_benchmark() -> None:
    benchmark = json.loads((ROOT / "results" / "benchmark.json").read_text(encoding="utf-8"))
    by_scheme = {row["scheme"]: row for row in benchmark["results"]}
    falcon = by_scheme["Falcon-512"]
    mldsa = by_scheme["ML-DSA-44"]
    assert f"{falcon['measured_signature_bytes_median']:.0f} bytes" in README
    assert str(mldsa["measured_signature_bytes_median"]).split(".")[0] in README
    assert f"{falcon['verify']['median_ms']:.3f} ms" in README
    assert f"{mldsa['verify']['median_ms']:.3f} ms" in README
    for row in benchmark["results"]:
        assert str(row["measured_public_key_bytes"]) in README
        assert f"{row['verify']['median_ms']:.3f}" in README


def test_readme_gas_headlines_match_onchain_dump() -> None:
    gas = json.loads((ROOT / "results" / "onchain_gas.json").read_text(encoding="utf-8"))
    assert str(gas["results"]["ML-DSA-44"]["median"]) in README
    assert str(gas["results"]["Falcon-512-falcon8"]["median"]) in README
    assert str(gas["results"]["Falcon-1024"]["median"]) in README


def test_readme_nist_counts_match_result_dumps() -> None:
    acvp = json.loads((ROOT / "results" / "nist_acvp_mldsa.json").read_text(encoding="utf-8"))
    kat = json.loads((ROOT / "results" / "falcon_kat.json").read_text(encoding="utf-8"))
    public = acvp["sigver_public"]
    assert f"{public['matched']}/{public['checked']}" in README
    assert f"{acvp['keygen']['matched']}/{acvp['keygen']['checked']}" in README
    assert f"{acvp['siggen_deterministic']['matched']}/{acvp['siggen_deterministic']['checked']}" in README
    for row in kat["results"]:
        assert f"{row['verified']}/{row['records']}" in README
        assert f"{row['tampered_rejected']}/{row['records']}" in README
