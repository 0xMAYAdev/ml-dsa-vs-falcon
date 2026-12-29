# Changelog

## Phase 4 — Reports and visualization

- Added CSV export, matplotlib comparison charts, and
  `results/BENCHMARK_REPORT.md`.
- Added `generate_report.py` and `scripts/reproduce_all.py`.
- Charts are committed under `results/charts/` and embedded in the README.

## Phase 3 — Advanced performance

- Added `pqsig.advanced_perf`, which times signing and verification for
  32-byte, 1 KiB, and 1 MiB messages.
- Each operation reports mean, standard deviation, median, and
  nearest-rank percentiles. Machine metadata is collected automatically.
- `benchmark.py` is unchanged. A measured dump is in
  `results/advanced_perf.json`.

## CI fix after Phase 2

- Phase 2 CI failed on Python 3.10 because
  `test_malformed_signatures_return_false[Falcon-1024]` assumed that
  appending a zero byte always makes verification return `False`.
- liboqs 0.17.0 Falcon verify accepts an unpadded signature that has been
  padded with trailing zero bytes up to the padded length (666 for
  Falcon-512, 1280 for Falcon-1024). The tests now record that behaviour
  and still require rejection of a non-zero trailing byte.

## Phase 2 — Benchmark engine

- Added `pqsig.engine`, a CLI that runs the existing timing and memory
  measurements and writes one combined JSON result.
- `benchmark.py` and `memory.py` still work as before. The engine calls
  their measurement functions rather than replacing them.

## Phase 1 — Security testing

- Added `tests/test_security_phase1.py` for key freshness, varied messages,
  sampled signature and message bit flips, malformed signatures, and
  repeated sign/verify cycles.
- Documented observed liboqs-python behaviour: the malformed signature
  cases in that file returned `False` rather than raising. Wrong-length
  public keys still raise `ValueError`, as the earlier tests already check.
- Added a README section that states what Phase 1 tests and what it does
  not claim.
