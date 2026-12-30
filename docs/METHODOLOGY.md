# Methodology

## Research questions

1. What are the public-key, secret-key, and signature sizes of ML-DSA-44,
   ML-DSA-65, ML-DSA-87, Falcon-512, and Falcon-1024 as produced by liboqs
   0.17.0?
2. How long do key generation, signing, and verification take on the
   recorded machine, and how much do those timings move across independent
   processes?
3. What peak-RSS change is visible around those operations?
4. What Ethereum calldata gas do the public keys and signatures cost under
   EIP-2028, and under the EIP-7623 and EIP-7976 floors?
5. What verification gas do the vendored ZKNox contracts use for a valid
   liboqs signature?
6. Do liboqs ML-DSA verify results agree with the Wycheproof vectors and
   with the NIST ACVP sample vectors that match the interface being called?

## Hardware and software capture

Each measurement script records the versions it can see: Python, liboqs,
liboqs-python, and, where the script collects them, CPU model, logical CPU
count, memory, and OS. The dumps in `results/` are the record of the run
that produced the published tables. A later run on another machine will
not reproduce the same timings.

Pinned versions used for the published comparison:

- liboqs 0.17.0
- liboqs-python 0.17.0
- Foundry 1.11.0
- solc 0.8.30 for the ML-DSA and eight-lane Falcon profiles
- solc 0.8.25 for the original Falcon-512 profile
- Python 3.10 through 3.13 in CI

## Timing, warmup, and isolation

`benchmark.py` warms each operation, then times a fixed iteration count
with `time.perf_counter`. The default single-run dump uses 300 key
generations, 500 signatures, and 500 verifications, after 10 warmup
iterations. Mean, median, nearest-rank p50/p95/p99, sample standard
deviation, and a two-sided 95% Student-t interval for the mean are stored.

The interval is `mean ± t(0.975, n-1) * s / sqrt(n)`. It describes the
samples inside one process. Those samples are not independent, so the
interval is not a claim about other machines.

`scripts/run_benchmark_repeats.py` starts five separate `benchmark.py`
processes and stores each raw dump under `results/multirun/`. The
aggregate is the mean and sample standard deviation of the five per-run
medians, with a Student-t interval for that mean of medians. Five runs
are enough to show run-to-run movement. They are not a large sample.

No CPU pinning and no isolated core are used. The host is a shared VM.

## Size sources

Authoritative sizes are listed in `docs/SIZES.md`. Measured sizes in
`results/benchmark.json` are checked against those constants by the test
suite. Falcon signatures are variable length, so the measured table
reports min, max, mean, and median. ML-DSA signatures have fixed lengths.

`Falcon-padded-512` and `Falcon-padded-1024` are measured separately.
Their signature lengths are fixed at 666 and 1280 bytes. They are not
mixed into the unpadded comparison.

## Gas methods

Calldata gas is computed from the byte string:

- EIP-2028: 4 gas per zero byte and 16 gas per non-zero byte
- EIP-7623 floor: 10 gas per zero byte and 40 gas per non-zero byte
- EIP-7976 floor: 64 gas per byte

These figures are calldata costs only. They exclude the 21,000 gas
transaction base cost.

On-chain verification gas is measured with Foundry `gasleft()` around the
verifier call. The ML-DSA measurement includes the helper static calls
made by the vendored contract. Falcon conversion from the liboqs encoding
to the compacted verifier input is done before the timed call. The
recorded scope is written in `results/onchain_gas.json`.

The Foundry tests also require a valid signature to be accepted and a
tampered signature or wrong message to be rejected. The gas tests assert
that the measured call stays inside a tolerance band around the recorded
baseline.

## Validity checks

- Round-trip and tamper tests call liboqs directly.
- Wycheproof ML-DSA verify vectors are checked against liboqs.
- Mapped Wycheproof cases are checked against the vendored on-chain
  verifiers. Cases whose public key is not the FIPS length are left
  unmapped.
- NIST ACVP sample vectors are checked by `scripts/run_nist_acvp_mldsa.py`.
  Public liboqs verify is used for external pure sigVer. Key generation
  and deterministic signing use exported internal symbols, because the
  public header does not expose a seed or a deterministic signing API.
- Falcon round-3 KAT records are converted from the reference attached
  signed-message layout to the liboqs detached layout, then passed to
  liboqs verify. A tampered converted signature is the negative control.

## Threats to validity

- Timings come from one shared VM. They rank the schemes on that host.
  They do not predict another CPU.
- The Student-t interval on within-process samples treats dependent
  timings as if they were independent. It is a descriptive spread.
- On-chain gas measures the vendored contracts and the compiler settings
  in `evm/foundry.toml`. A different compiler profile will move the gas.
- The Falcon KAT check depends on the documented conversion from the
  round-3 attached signed message to the liboqs detached signature. The
  compressed bytes and the nonce are not changed.
- This repository does not audit the side-channel behaviour of liboqs or
  of the Solidity verifiers.

## Reproducibility

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python scripts/reproduce_all.py
```

`requirements.lock` pins the Python packages. liboqs-python 0.17.0 builds
or loads liboqs 0.17.0. The Docker image and the devcontainer use the
same lock file.

## References

- NIST FIPS 204, Module-Lattice-Based Digital Signature Standard
- Falcon round-3 specification and KAT files, https://falcon-sign.info/
- NIST ACVP-Server gen-val JSON, https://github.com/usnistgov/ACVP-Server
- Open Quantum Safe liboqs 0.17.0
- EIP-2028, EIP-7623, EIP-7976
- ZKNoxHQ/ETHDILITHIUM and ZKNoxHQ/ETHFALCON
