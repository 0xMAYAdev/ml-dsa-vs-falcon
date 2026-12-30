# Review

This is a maintainer review of the repository after the quality pass. Each
item states the weakness and what changed.

## Correctness

1. Timing summaries had no confidence interval. `pqsig/stats.py` now records
   a two-sided 95% Student-t interval. The interval describes the samples in
   that run. It is not a portable claim.
2. A single benchmark process hid run-to-run movement.
   `scripts/run_benchmark_repeats.py` stores five raw runs and an aggregate.
3. Padded Falcon identifiers were easy to confuse with unpadded Falcon.
   `scripts/measure_falcon_padded.py` measures them separately, and
   `docs/SIZES.md` labels both encodings.
4. NIST ACVP sample vectors were not checked. Public liboqs verify matched
   45/45 external pure sigVer cases. Exported internal symbols matched
   75/75 key-generation cases and 180/180 deterministic signing cases.
   Hedged signing was not compared.
5. The first Falcon KAT check passed the attached signature bytes to
   liboqs unchanged, and liboqs rejected every record. That rejection was
   a format mismatch. The reference `crypto_sign_open` layout is now
   converted to the liboqs detached form: header `0x30 + logn`, the
   40-byte nonce, and the unchanged compressed signature. liboqs accepted
   100/100 Falcon-512 records and 100/100 Falcon-1024 records. A tampered
   converted signature was rejected in every case.

## Rigor

6. Size tables mixed measured lengths with standard lengths. `docs/SIZES.md`
   cites FIPS 204, the Falcon submission `api.h`, and liboqs 0.17.0, and
   separates those sources.
7. Gas tests printed gas and did not fail on a large change. The Foundry
   gas tests now require the call to stay inside a tolerance band, and they
   still require a valid signature to pass and a tampered signature to fail.
8. README headline numbers can drift from the JSON dumps.
   `tests/test_readme_numbers.py` checks the headline size, timing, gas,
   and NIST counts against those dumps.

## Reproducibility

9. `requirements.txt` pinned three packages and left the rest floating.
   `requirements.lock` pins the resolved set with hashes.
10. There was no container definition. `Dockerfile` and
    `.devcontainer/devcontainer.json` install the lock file and require
    liboqs 0.17.0.
11. CI installed `requirements.txt`. It now installs `requirements.lock`
    and asserts liboqs 0.17.0.

## Structure and docs

12. The module layout was only visible by reading the tree.
    `docs/ARCHITECTURE.md` describes modules, scripts, data flow, and
    outputs.
13. Measurement choices were spread across script docstrings.
    `docs/METHODOLOGY.md` records the questions, timing method, gas scope,
    validity checks, and threats.
14. CSV export covered three JSON dumps. It now covers the benchmark,
    multi-run, advanced performance, memory, calldata, on-chain gas,
    ERC-4337 model, Wycheproof, and padded Falcon dumps.

## Tests, CI, and presentation

15. There was no linter or type checker. CI now runs ruff, `ruff format
    --check`, and mypy on `pqsig/`. Vendored `third_party/` code is excluded
    from ruff.
16. Coverage was not reported. CI runs pytest with `--cov=pqsig`.
17. The README opened with a long background section. It now opens with an
    abstract, headline numbers, one chart, a three-command quickstart,
    badges, and a table of contents. `examples/` has two small scripts.
18. `docs/index.html` is generated from the result JSON and can be sorted
    and filtered. GitHub Pages is not enabled on the repository
    (`has_pages` is false), so there is no public Pages URL yet.

## Remaining limitations

- Timings are from one shared VM.
- The on-chain gas numbers measure vendored contracts, not a precompile.
- The Falcon KAT result depends on the documented conversion from the
  round-3 attached signed message to the liboqs detached signature.
- Hedged ML-DSA signing is randomized, so those ACVP signatures cannot be
  reproduced.
- The public liboqs header does not declare the seed and deterministic
  signing entry points. Those checks call exported internal symbols.
- macOS is not part of CI.
- GitHub Pages is not enabled.
