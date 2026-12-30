# Changelog

## v1.1.0

- Converted Falcon round-3 KAT signed messages to the liboqs detached
  signature form and recorded 100/100 verifies for Falcon-512 and
  Falcon-1024, with 100/100 tampered signatures rejected.

## v1.0.0

- Added architecture, methodology, size, and review documents.
- Pinned the Python environment with `requirements.lock`, a Dockerfile, and a devcontainer.
- Recorded five independent benchmark runs, Student-t intervals, and padded Falcon measurements.
- Added NIST ACVP ML-DSA checks and a Falcon round-3 KAT verify check.
- Added gas tolerance bands, CSV exports, a generated comparison page, ruff, mypy, and coverage.

## Report follow-up

- Recorded the ERC-4337 prototype confirmation in `docs/TECHNICAL_REPORT.md`.
- Explained the liboqs Falcon zero-padding acceptance in plain terms.

## Accuracy follow-up for Phases 5–6

- Rechecked the ETHDILITHIUM pin `5013754`. It already contains
  `76eb9c4` and `f04d3ed`. The later tip `eb194b8` did not change the
  vendored `src/ZKNOX_dilithium.sol` verifier, so the pin stayed in place.
- Re-ran the eight-lane Falcon verifiers against fresh liboqs signatures.
- Mapped Wycheproof context cases and wrong-length signatures onto the
  on-chain ML-DSA verifiers. 619 cases matched. Twelve wrong-length public
  keys stayed unmapped.
- Tabulated calldata costs under EIP-2028, the EIP-7623 floor, and the
  EIP-7976 64 gas/byte floor. Corrected the EIP-7623 mainnet date to
  Pectra, 7 May 2025.

## Phase 6 — NIST status and Wycheproof

- Recorded FIPS 204 as published and FIPS 206 / FN-DSA as still in
  standardization, from the NIST PQC page updated 14 December 2026.
- Ran C2SP Wycheproof ML-DSA verify vectors against liboqs. All mapped
  cases matched. Wycheproof has no Falcon vectors.
- Mapped Wycheproof cases with FIPS public-key lengths onto the vendored
  on-chain ML-DSA verifiers.
- Added `docs/TECHNICAL_REPORT.md`.

## Phase 5 — Web3 measurements

- Confirmed the pinned ETHDILITHIUM commit already contains the December
  2026 z-norm and public-key length fixes. The pin was left in place.
- Vendored experimental `ZKNOX_falcon8` and `ZKNOX_falcon1024`, converted
  liboqs keys with the published helpers, and measured verification gas.
- Added a minimal ML-DSA-44 `validateUserOp` account prototype.
- Reported calldata costs under EIP-2028, the EIP-7623 floor, and the
  EIP-7976 64 gas/byte floor, with mainnet status labelled.
- Added a Related work section.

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
