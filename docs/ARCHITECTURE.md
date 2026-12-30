# Architecture

This repository compares ML-DSA and Falcon. It does not implement either
signature scheme. Key generation, signing, and verification go through
liboqs 0.17.0 and liboqs-python 0.17.0.

## Modules

| Path | Role |
| --- | --- |
| `pqsig/schemes.py` | Scheme names and liboqs metadata |
| `pqsig/stats.py` | Mean, median, percentiles, sample standard deviation, and a two-sided 95% Student-t interval |
| `pqsig/machine.py` | CPU, memory, OS, and library versions |
| `pqsig/advanced_perf.py` | Sign and verify timings across message sizes |
| `pqsig/calldata.py` | EIP-2028 calldata gas and the EIP-7623 / EIP-7976 floors |
| `pqsig/export.py` | CSV export for every committed results dataset |
| `pqsig/charts.py` | PNG charts from the JSON dumps |
| `pqsig/engine.py` | Optional comparison engine dump |

## Entry points

These scripts keep their existing command lines:

- `demo.py` — generate, sign, verify, and tamper-check
- `benchmark.py` — sizes and timings for the five default schemes
- `memory.py` — peak RSS deltas
- `calldata_cost.py` — calldata gas
- `onchain_gas.py` — Foundry verification gas
- `erc4337_cost.py` — calldata plus verification model
- `generate_report.py` — CSV, charts, and `results/BENCHMARK_REPORT.md`

Additional scripts:

- `scripts/run_benchmark_repeats.py` — five independent `benchmark.py` processes
- `scripts/measure_falcon_padded.py` — `Falcon-padded-512` and `Falcon-padded-1024`
- `scripts/run_wycheproof_mldsa.py` — Wycheproof ML-DSA verify vectors
- `scripts/run_nist_acvp_mldsa.py` — NIST ACVP ML-DSA vectors
- `scripts/run_falcon_kat.py` — Falcon round-3 KAT verify
- `scripts/generate_html.py` — `docs/index.html`
- `scripts/reproduce_all.py` — full measurement pass

## Data flow

```text
liboqs
  -> benchmark.py / memory.py / calldata_cost.py
  -> results/*.json
  -> pqsig.export and pqsig.charts
  -> results/*.csv, results/charts/*.png, results/BENCHMARK_REPORT.md
  -> scripts/generate_html.py
  -> docs/index.html

liboqs fixtures
  -> scripts/prepare_onchain_vectors.py
  -> evm/fixtures
  -> Foundry verifier tests
  -> results/onchain_gas.json
```

## Outputs

`results/` holds the JSON dumps, CSV tables, charts, and the generated
Markdown report. `docs/index.html` is the static comparison page.
On-chain fixtures under `evm/fixtures/` are generated locally and are not
the source of the published gas table; that table comes from
`results/onchain_gas.json`.

## What this repository does not contain

There is no ML-DSA or Falcon implementation here. The Solidity verifiers
are vendored from ZKNoxHQ/ETHDILITHIUM and ZKNoxHQ/ETHFALCON. Their gas
numbers measure those contracts, not a protocol-native precompile.
