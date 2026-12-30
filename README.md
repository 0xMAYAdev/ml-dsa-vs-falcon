# ML-DSA vs Falcon

[![CI](https://github.com/0xMAYAdev/ml-dsa-vs-falcon/actions/workflows/ci.yml/badge.svg)](https://github.com/0xMAYAdev/ml-dsa-vs-falcon/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)

This repository measures ML-DSA (FIPS 204) and Falcon with liboqs 0.17.0 and
records sizes, timings, memory, Ethereum calldata cost, and verification gas
for vendored ZKNox contracts. It does not implement either signature scheme.

On the recorded run, Falcon-512 signatures had a median length of 655 bytes
and ML-DSA-44 signatures were 2420 bytes. Median verify times were 0.086 ms
for Falcon-512 and 0.037 ms for ML-DSA-44. The vendored eight-lane Falcon-512
verifier used a median 336175 gas, the Falcon-1024 verifier used a median
646597 gas, and the ML-DSA-44 verifier used a median 518373 gas. Those timings are from one shared VM. They are not portable
constants.

![Signature sizes](results/charts/signature_sizes.png)

## Quickstart

```bash
python -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.lock
python demo.py
```

## Contents

- [Why this matters](#why-this-matters)
- [Install](#install)
- [Run](#run)
- [Data sizes](#data-sizes)
- [Performance](#performance)
- [Onchain verification](#onchain-verification)
- [NIST validation](#nist-validation-phase-6)
- [Tests, robustness, and CI](#tests-robustness-and-ci)
- [License](#license)

A small, runnable comparison of two lattice-based post-quantum signature
schemes:

- **ML-DSA** (formerly CRYSTALS-Dilithium), specified in NIST **FIPS 204**
- **Falcon**, selected by NIST for standardization as **FN-DSA** (FIPS 206)

The code does **not** implement either scheme. Key generation, signing, and
verification all go through **liboqs 0.17.0** via **liboqs-python 0.17.0**.

This repository is aimed at Web3 / Ethereum developers who need the practical
trade-offs: sizes, speed, memory, calldata cost, implementation complexity,
and what those numbers mean if a signature has to be checked onchain.

## Why this matters

A cryptographically relevant quantum computer would break the elliptic-curve
signatures used by Ethereum accounts (ECDSA over secp256k1) and by many other
chains. NIST finalized ML-DSA in FIPS 204 on 13 August 2024. Falcon was
selected for standardization in 2022; as of NIST’s 14 December 2026 PQC page,
Falcon is still listed as “selected for ongoing standardization,” and FIPS 206
had not been published.

These schemes already show up in public crypto challenges that keep a normal
elliptic-curve key **and** add a post-quantum signature:

- **BrainBlox / BloxVault** uses **ML-DSA-44** as a second signature on top of
  a Solana Ed25519 wallet key. The published bounty model is: the classical
  wallet key may be known, and funds still should not move without a valid
  ML-DSA-44 signature.
- The **Mythos Challenge** (qVAULT) uses **Falcon / FN-DSA** as a second lock
  on top of a published ECC private key. The vault is on HyperEVM; withdrawals
  require both the classical key and a Falcon signature.

Ethereum itself is preparing for post-quantum security. Official Ethereum
materials describe a move toward hash-based signatures for the protocol
(leanSPHINCS for accounts, leanXMSS for validators) and account-level
migration via frame transactions. Separately, smart accounts (ERC-4337,
EIP-7702, and the planned frame-transaction path) can already experiment with
verifying other schemes in contract code. For any of those designs, public-key
bytes, signature bytes, and verification cost dominate the onchain bill.
ML-DSA and Falcon are the two lattice signatures developers most often compare
for that job.

## Install

You need Python 3.10+, a C compiler, CMake, Git, and OpenSSL development
headers. On Debian / Ubuntu:

```bash
sudo apt update
sudo apt install -y build-essential cmake ninja-build libssl-dev git python3-pip python3-venv
```

Then:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The PyPI package `liboqs-python==0.17.0` is only the Python wrapper. If liboqs
is not already installed, the first `import oqs` downloads and builds
**liboqs 0.17.0**. That first import can take several minutes.

## Run

```bash
python demo.py
python benchmark.py --json-out results/benchmark.json
python memory.py --json-out results/memory.json
python calldata_cost.py --json-out results/calldata.json
python -m pqsig.engine --json-out results/engine.json
python -m pqsig.advanced_perf --json-out results/advanced_perf.json
python generate_report.py
python scripts/reproduce_all.py
pytest -q
```

Onchain verification needs Foundry, Node, and the vendored helpers:

```bash
npm install --omit=dev --prefix third_party/ETHDILITHIUM/js
forge install foundry-rs/forge-std --no-commit --root evm
python scripts/prepare_onchain_vectors.py
(cd evm && forge test --match-contract MLDSAVerifyTest -vv)
(cd evm && forge test --match-contract MLDSAAccountTest -vv)
(cd evm && FOUNDRY_PROFILE=falcon forge test --match-contract FalconVerifyTest -vv)
(cd evm && FOUNDRY_PROFILE=falcon8 forge test --match-contract Falcon8VerifyTest -vv)
python scripts/run_wycheproof_mldsa.py
python scripts/prepare_wycheproof_onchain.py
python scripts/run_wycheproof_onchain.py
python onchain_gas.py --samples 5 --json-out results/onchain_gas.json
python erc4337_cost.py --json-out results/erc4337_cost.json
```

`demo.py` exits 0 only if every scheme verifies a real signature and rejects
both a tampered message and a tampered signature.

`benchmark.py` defaults to 10 warmup rounds, 300 key generations, 500
signatures, and 500 verifications per parameter set. Override with
`--keygen-iters`, `--sign-iters`, `--verify-iters`, and `--warmup`.
Timings are from one process on a shared cloud VM, with no CPU pinning.

## Data sizes

The size numbers below come from running the included `benchmark.py` in this
environment. They are **not** copied from a datasheet.

Measured with `python benchmark.py --json-out results/benchmark.json` on
Linux x86_64, Python 3.12.3, liboqs-python 0.17.0, liboqs 0.17.0.
Iterations: 10 warmup, 300 keygen, 500 sign, 500 verify. Message length: 34
bytes. The raw dump is in [`results/benchmark.json`](results/benchmark.json).

| Scheme | NIST level | Public key | Secret key | Signature min | Signature max | Signature mean | Signature median | Library max sig |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ML-DSA-44 | 2 | 1312 | 2560 | 2420 | 2420 | 2420.0 | 2420.0 | 2420 |
| ML-DSA-65 | 3 | 1952 | 4032 | 3309 | 3309 | 3309.0 | 3309.0 | 3309 |
| ML-DSA-87 | 5 | 2592 | 4896 | 4627 | 4627 | 4627.0 | 4627.0 | 4627 |
| Falcon-512 | 1 | 897 | 1281 | 649 | 663 | 655.128 | 655.0 | 752 |
| Falcon-1024 | 5 | 1793 | 2305 | 1261 | 1280 | 1270.684 | 1271.0 | 1462 |

All sizes are bytes. ML-DSA encodings are fixed-length. Falcon signatures
from liboqs’s unpadded `Falcon-512` / `Falcon-1024` identifiers are
variable-length, so min, max, mean, and median are all reported, together
with the library’s maximum buffer length.

FIPS 204 fixes ML-DSA sizes at:

| Parameter set | Private key | Public key | Signature |
| --- | ---: | ---: | ---: |
| ML-DSA-44 | 2560 | 1312 | 2420 |
| ML-DSA-65 | 4032 | 1952 | 3309 |
| ML-DSA-87 | 4896 | 2592 | 4627 |

The Falcon submission reports public keys of 897 bytes (Falcon-512) and 1793
bytes (Falcon-1024), and padded signature lengths of 666 and 1280 bytes.
liboqs’s unpadded identifiers expose a larger maximum signature length; the
benchmark records the actual encoded length returned by the library.

NIST security categories are **not** the same across the smallest parameter
sets: liboqs lists Falcon-512 as category 1 and ML-DSA-44 as category 2. A
closer category-5 comparison is Falcon-1024 versus ML-DSA-87.

## Performance

Timings below are from the same `benchmark.py` run as the size table.
Keygen timing measures only `generate_keypair()`. Secret-key export is done
afterwards so the secret-key size can be recorded, and is not included in
the keygen time. Percentiles use the nearest-rank method. Throughput is
`1000 / time_ms`, computed separately from the mean and from the median.
Shared-VM noise can inflate the mean and the upper percentiles, so median
and p50 are the more stable figures.

| Scheme | Op | Mean ms | Median ms | p50 ms | p95 ms | p99 ms | ops/s from mean | ops/s from median |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ML-DSA-44 | keygen | 0.039 | 0.037 | 0.037 | 0.045 | 0.082 | 25734.2 | 26850.0 |
| ML-DSA-44 | sign | 0.108 | 0.091 | 0.091 | 0.246 | 0.313 | 9244.9 | 11018.6 |
| ML-DSA-44 | verify | 0.039 | 0.037 | 0.037 | 0.045 | 0.070 | 25774.5 | 27024.8 |
| ML-DSA-65 | keygen | 0.059 | 0.059 | 0.059 | 0.066 | 0.085 | 16811.9 | 17005.4 |
| ML-DSA-65 | sign | 0.175 | 0.148 | 0.148 | 0.377 | 0.545 | 5700.4 | 6770.5 |
| ML-DSA-65 | verify | 0.058 | 0.058 | 0.058 | 0.066 | 0.078 | 17178.6 | 17312.4 |
| ML-DSA-87 | keygen | 0.087 | 0.085 | 0.085 | 0.100 | 0.124 | 11546.1 | 11811.3 |
| ML-DSA-87 | sign | 0.199 | 0.170 | 0.170 | 0.396 | 0.534 | 5023.0 | 5865.7 |
| ML-DSA-87 | verify | 0.085 | 0.084 | 0.084 | 0.097 | 0.110 | 11805.1 | 11926.5 |
| Falcon-512 | keygen | 12.379 | 10.092 | 10.061 | 24.070 | 31.585 | 80.8 | 99.1 |
| Falcon-512 | sign | 0.357 | 0.353 | 0.353 | 0.388 | 0.418 | 2800.9 | 2831.1 |
| Falcon-512 | verify | 0.088 | 0.086 | 0.086 | 0.098 | 0.153 | 11350.4 | 11607.2 |
| Falcon-1024 | keygen | 42.301 | 36.626 | 36.625 | 80.631 | 102.636 | 23.6 | 27.3 |
| Falcon-1024 | sign | 0.677 | 0.694 | 0.694 | 0.794 | 0.860 | 1477.1 | 1440.2 |
| Falcon-1024 | verify | 0.161 | 0.164 | 0.164 | 0.195 | 0.261 | 6224.2 | 6080.7 |

This run used a shared cloud VM with no CPU pinning. The mean can sit above
the median when the host is noisy. Re-run the script on the machine you care
about before treating any timing as portable.

Falcon key generation is much slower than ML-DSA key generation in this
library. Signing and verification are closer, and verification is the
operation an onchain checker would repeat.

## Memory usage

`memory.py` measures each operation in a fresh subprocess and reports peak
RSS from `resource.getrusage(ru_maxrss)`.

- **Keygen baseline**: import liboqs and construct the Signature objects.
- **Sign baseline**: that import, plus one key generation.
- **Verify baseline**: the sign baseline, plus one signature.
- **Delta**: operation-process peak minus the matching baseline-process peak.

A zero or negative delta means the operation did not raise peak RSS above
that baseline. It does **not** mean the operation allocates nothing. Sign
and verify mostly reuse memory already touched by key generation, and
separate subprocesses do not share an identical peak, so a small negative
median is measurement noise rather than a memory release.

tracemalloc still reports only the Python heap. Native liboqs allocations
show up in `ru_maxrss` only when they raise the process peak. This is not a
native allocator profile.

The table reports medians across 7 subprocess trials.

Measured with `python memory.py --json-out results/memory.json` on the same
host and library versions as the benchmark. Raw dump:
[`results/memory.json`](results/memory.json).

| Scheme | Op | tracemalloc peak (bytes) | Baseline peak RSS (bytes) | Operation peak RSS (bytes) | Peak RSS delta (bytes) |
| --- | --- | ---: | ---: | ---: | ---: |
| ML-DSA-44 | keygen | 13043 | 23027712 | 25587712 | 2560000 |
| ML-DSA-44 | sign | 12860 | 25706496 | 25739264 | 45056 |
| ML-DSA-44 | verify | 14812 | 25718784 | 25559040 | -151552 |
| ML-DSA-65 | keygen | 15795 | 23027712 | 25726976 | 2699264 |
| ML-DSA-65 | sign | 14638 | 25747456 | 25763840 | 12288 |
| ML-DSA-65 | verify | 16341 | 25731072 | 25739264 | 40960 |
| ML-DSA-87 | keygen | 17939 | 23027712 | 25755648 | 2727936 |
| ML-DSA-87 | sign | 17274 | 25759744 | 25792512 | 45056 |
| ML-DSA-87 | verify | 18299 | 25739264 | 25731072 | 114688 |
| Falcon-512 | keygen | 10933 | 23027712 | 25903104 | 2875392 |
| Falcon-512 | sign | 9426 | 25886720 | 25915392 | 16384 |
| Falcon-512 | verify | 12629 | 25894912 | 25833472 | 24576 |
| Falcon-1024 | keygen | 13750 | 23027712 | 25919488 | 2891776 |
| Falcon-1024 | sign | 10753 | 25894912 | 25915392 | 20480 |
| Falcon-1024 | verify | 14142 | 25911296 | 25911296 | -8192 |

Key generation raised median peak RSS by about 2.6–2.9 MB above the
import-only baseline. After a key already exists, one more sign or verify
changed median peak RSS by only tens of kilobytes, and two verify medians
were slightly negative. The ~25 MB figures are the whole Python + liboqs
process. They are not the working set of one signature.

## How ML-DSA and Falcon differ

Both schemes are lattice-based, and both are believed to resist known quantum
attacks. They are not the same construction.

**Lattice family.** ML-DSA is a Fiat-Shamir signature over **module lattices**
(Module-LWE / Module-SIS). Falcon is a hash-and-sign signature over **NTRU
lattices**, using fast Fourier sampling. ML-DSA arithmetic is integer-only.
Falcon signing, in the widely deployed implementations, uses floating-point
(or carefully emulated floating-point) Gaussian sampling.

**Signature vs key size.** Falcon’s main practical advantage is compactness:
its signatures are substantially shorter than ML-DSA signatures at comparable
security categories, and its public keys are also smaller. That matters
onchain, where every extra calldata byte is paid for on every verification.
ML-DSA pays for larger keys and signatures with a simpler implementation
story and a **final** NIST standard.

**Implementation complexity.** ML-DSA is the conservative default for new
systems: FIPS 204 is published, signing and verification use integer
arithmetic, and encodings are fixed-length. Falcon is harder to implement
safely. Correct Falcon signing depends on sampling from the right discrete
Gaussian; a biased sampler can leak the private key. Verification is easier
than signing, but a chain still has to agree on a canonical encoding.

**Floating-point and constant-time concerns.** Falcon’s reference design uses
IEEE-754 floating point in key generation and signing. Hardware floating-point
units, and conversions between integers and floats, have a history of
side-channel leakage. Constant-time Falcon implementations exist, including
integer emulation of the floating-point operations, but they are easier to
get wrong than ML-DSA’s integer code. NIST’s September 2026 note on FIPS 206
said the planned Falcon-based standard would specify **fixed-point**
arithmetic for key generation and signing; that draft was still unpublished
when this README was written, so production claims of “FIPS 206 compliance”
are premature.

**When to pick each.**

- Prefer **ML-DSA** when you want the finalized NIST signature, simpler
  constant-time engineering, and can afford ~2.4–4.6 KB signatures. ML-DSA-44
  is the parameter set used by the BrainBlox-style ML-DSA-44 challenges.
- Prefer **Falcon** when signature size is the binding constraint, as in the
  Mythos / FN-DSA vault design, **and** you can rely on a reviewed
  implementation rather than writing the sampler yourself.
- For Ethereum accounts today, neither scheme is a drop-in replacement for
  ECDSA. Verification has to live in a smart account or in a future protocol
  change, and Ethereum’s published protocol plan currently emphasizes
  hash-based signatures. Lattice signatures remain relevant for hybrid vaults,
  application-level checks, and any account design that chooses them
  explicitly.

## Onchain verification

On Ethereum, an externally owned account can only be authorized by ECDSA.
A contract wallet can verify any scheme it implements, which is why
post-quantum experiments show up as ERC-4337 / smart-account verifiers rather
than as a new EOA signature type.

### Calldata cost (measured here)

`calldata_cost.py` generates a real keypair and signatures, counts zero and
non-zero bytes, and prices those bytes under three labelled rules:

- [EIP-2028](https://eips.ethereum.org/EIPS/eip-2028), the classic rule:
  4 gas per `0x00` byte and 16 gas per non-zero byte.
- [EIP-7623](https://eips.ethereum.org/EIPS/eip-7623) floor: 10 gas per
  zero byte and 40 gas per non-zero byte. This floor has been live on
  Ethereum mainnet since Pectra on 7 May 2025.
- [EIP-7976](https://eips.ethereum.org/EIPS/eip-7976) floor: 64 gas per
  calldata byte, zero or non-zero. As of 29 December 2026 this floor was
  live on Sepolia and Hoodi. Mainnet activation is scheduled for
  26 January 2027, so it is not current mainnet pricing.

The floors apply when execution gas is below the floor. A verifier that
burns hundreds of thousands of execution gas usually stays on the 4 / 16
rate. The floor is still the minimum the transaction must reserve.

These costs are exact for the bytes that were generated. They are **not**
a full transaction cost. They exclude the 21,000 gas base cost and ABI
encoding of `bytes` arguments (offset and length words).

Measured with `python calldata_cost.py --json-out results/calldata.json`,
40 signatures per scheme. Public-key gas is for the one generated public
key in that run; signature gas varies with the zero-byte count, and for
Falcon also with signature length. Raw dump:
[`results/calldata.json`](results/calldata.json).

EIP-2028, classic 4 / 16:

| Scheme | Public key bytes | Public key zero / nonzero | Public key gas | Signature gas min | Signature gas median | Signature gas max | Public key + signature gas median |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| ML-DSA-44 | 1312 | 5 / 1307 | 20932 | 38156 | 38384 | 38552 | 59316 |
| ML-DSA-65 | 1952 | 4 / 1948 | 31184 | 52392 | 52578 | 52764 | 83762 |
| ML-DSA-87 | 2592 | 10 / 2582 | 41352 | 73420 | 73600 | 73840 | 114952 |
| Falcon-512 | 897 | 5 / 892 | 14292 | 10404 | 10454 | 10576 | 24746 |
| Falcon-1024 | 1793 | 7 / 1786 | 28604 | 20204 | 20304 | 20388 | 48908 |

EIP-7623 floor, 10 / 40, live on mainnet:

| Scheme | Public key floor gas | Signature floor gas median | Public key + signature floor gas median |
| --- | ---: | ---: | ---: |
| ML-DSA-44 | 52330 | 95960 | 148290 |
| ML-DSA-65 | 77960 | 131445 | 209405 |
| ML-DSA-87 | 103380 | 184000 | 287380 |
| Falcon-512 | 35730 | 26135 | 61865 |
| Falcon-1024 | 71510 | 50760 | 122270 |

EIP-7976 floor, 64 gas/byte, live on Sepolia and Hoodi, not yet on mainnet:

| Scheme | Public key floor gas | Signature floor gas median | Public key + signature floor gas median |
| --- | ---: | ---: | ---: |
| ML-DSA-44 | 83968 | 154880 | 238848 |
| ML-DSA-65 | 124928 | 211776 | 336704 |
| ML-DSA-87 | 165888 | 296128 | 462016 |
| Falcon-512 | 57408 | 41856 | 99264 |
| Falcon-1024 | 114752 | 81280 | 196032 |

If the public key is already stored by the account, only the signature
calldata is paid on each verification. If the key travels with the
transaction, add the public-key column.

### Measured verification gas

These numbers were measured in this repository. A gas figure is reported
only after the same Foundry run accepted a real liboqs signature and
rejected a tampered signature and a wrong message.

The verifiers are pinned copies of published contracts, not rewrites. See
[`third_party/PROVENANCE.md`](third_party/PROVENANCE.md).

| Scheme | Verifier | Commit | Compiler | EVM | Key input | Median gas | Min | Max |
| --- | --- | --- | --- | --- | --- | ---: | ---: | ---: |
| ML-DSA-44 | ZKNox `ZKNOX_dilithium` | `5013754f621833f1aaf7c2dd40cffb5dd363bf76` | solc 0.8.30, via IR, 1,000,000 optimizer runs | Osaka | expanded 21,216-byte key in calldata | 518,373 | 518,289 | 518,799 |
| ML-DSA-65 | ZKNox `ZKNOX_dilithium65` | same | same | Osaka | expanded 38,112-byte key in calldata | 670,381 | 670,103 | 670,579 |
| ML-DSA-87 | ZKNox `ZKNOX_dilithium87` | same | same | Osaka | expanded 67,680-byte key in calldata | 1,043,946 | 1,043,596 | 1,044,402 |
| Falcon-512 | ZKNox `ZKNOX_falcon` | `70ba38a006fd1d4b7cb916cdc6cc13b898fe02a3` | solc 0.8.25, 10,000 optimizer runs | Cancun | compacted NTT key and compacted signature, converted with the published ETHFALCON helpers | 3,719,803 | 3,494,167 | 3,722,215 |
| Falcon-512 | ZKNox `ZKNOX_falcon8` | `78e591fdd04c434cd73e4a4e311fcbf8868b5819` (`exp/pq-verifier-gas`) | solc 0.8.30, via IR, 1,000,000 optimizer runs | Cancun | subring-form key from the published ETHFALCON helpers | 336,175 | 312,569 | 336,955 |
| Falcon-1024 | ZKNox `ZKNOX_falcon1024` | same experimental commit | same | Cancun | subring-form key from the published ETHFALCON helpers | 646,597 | 622,471 | 646,597 |

Each median is from 3 independently generated liboqs signatures, measured
with Foundry 1.11.0. The gas is `gasleft()` around the verifier call from
the test contract. It includes the CALL and, for ML-DSA and the eight-lane
Falcon verifiers, the Keccak helper STATICCALLs. It excludes the 21,000 gas
transaction base cost and calldata.

ML-DSA signatures are the raw FIPS 204 bytes from liboqs, with an empty
context. The FIPS public key is expanded off-chain by the published
ETHDILITHIUM JavaScript helpers before the call. Falcon-512 liboqs output
is the NIST public key (`0x09`, 897 bytes) and a detached compressed
signature (`0x39`). The verifier does not take those bytes directly, so the
test converts them with the published ETHFALCON decoders, NTT, and
compaction helpers, then measures only `verify`.

Falcon gas was not constant across signatures. The table reports the median
and the observed range from this run.

The pinned ETHDILITHIUM commit `5013754` already contains the 3 December
2026 strict z-norm fix (`76eb9c4`) and the 13 December 2026 public-key
length fix (`f04d3ed`). The expanded-key verifiers used here reject a key
whose length is not the expanded size. A later ETHDILITHIUM tip,
`eb194b8`, did not change the `src/` verifier files used by this
repository, so the pin was left in place and the gas figures were
re-measured on that pin.

`ZKNOX_falcon8` and `ZKNOX_falcon1024` are NIST SHAKE256 verifiers. They do
not take the NIST public key directly. This repository converts a liboqs
key with the published helpers `replay.subring_key` and `replay.pack_key`,
then checks that a real liboqs signature is accepted and that a tampered
signature and a wrong message are rejected. Only after that check is a gas
number reported. The older `ZKNOX_falcon` measurement is kept.

Reproduce with the Foundry commands in [Run](#run). Raw dump:
[`results/onchain_gas.json`](results/onchain_gas.json).

### ERC-4337 authorization cost

This is a narrow model of one smart-account signature check:

`authorization gas = EIP-2028 calldata gas + verification gas`

Measured inputs: the calldata bytes below, and the verification-gas medians
above, including the experimental `ZKNOX_falcon8` and `ZKNOX_falcon1024`
medians. Cited input: `ecrecover` costs 3,000 gas
([Ethereum Yellow Paper](https://ethereum.github.io/yellowpaper/paper.pdf)
precompile schedule). A Foundry wrapper around `ecrecover` measured 3,859
gas in this repo; the table uses the cited 3,000 gas precompile cost, not
that wrapper measurement.

Assumptions:

- The account already exists. Key registration is not included.
- "Stored key" means the account already holds the key form the verifier
  needs: the expanded ML-DSA key, or the compacted Falcon NTT key. Only the
  signature form consumed by that verifier is posted.
- "Key sent" means those key bytes travel in the same calldata as the
  signature.
- ECDSA posts a 65-byte signature and recovers the key. The measured
  signature in this run had 65 non-zero bytes.
- Excluded: the 21,000 gas base cost, ERC-4337 EntryPoint overhead, bundler
  fees, storage reads and writes, rollup L1 data fees, and the EIP-7623 /
  EIP-7976 calldata floors.

| Scenario | Calldata bytes | Calldata gas | Verification gas | Verification source | Authorization gas |
| --- | ---: | ---: | ---: | --- | ---: |
| ECDSA, stored key | 65 | 1,040 | 3,000 | cited `ecrecover` | 4,040 |
| ML-DSA-44, stored expanded key | 2,420 | 38,432 | 518,373 | measured here | 556,805 |
| ML-DSA-44, expanded key sent | 23,636 | 307,628 | 518,373 | measured here | 826,001 |
| ML-DSA-65, stored expanded key | 3,309 | 52,584 | 670,381 | measured here | 722,965 |
| ML-DSA-65, expanded key sent | 41,421 | 536,676 | 670,381 | measured here | 1,207,057 |
| ML-DSA-87, stored expanded key | 4,627 | 73,756 | 1,043,946 | measured here | 1,117,702 |
| ML-DSA-87, expanded key sent | 72,307 | 932,896 | 1,043,946 | measured here | 1,976,842 |
| Falcon-512, stored compacted key | 1,064 | 14,324 | 3,719,803 | measured here | 3,734,127 |
| Falcon-512, compacted key sent | 2,088 | 30,564 | 3,719,803 | measured here | 3,750,367 |
| Experimental Falcon-512 `ZKNOX_falcon8`, stored subring key | 1,064 | 14,132 | 336,175 | measured here, experimental and unaudited | 350,307 |
| Experimental Falcon-512 `ZKNOX_falcon8`, subring key sent | 2,088 | 30,420 | 336,175 | measured here, experimental and unaudited | 366,595 |
| Experimental Falcon-1024 `ZKNOX_falcon1024`, stored subring key | 2,088 | 28,068 | 646,597 | measured here, experimental and unaudited | 674,665 |
| Experimental Falcon-1024 `ZKNOX_falcon1024`, subring key sent | 4,136 | 60,620 | 646,597 | measured here, experimental and unaudited | 707,217 |

The experimental rows price the packed salt, compacted `s2`, and subring
key words that those verifiers consume. They are not a security review of
those contracts.

For a user paying this authorization cost, ECDSA remains far cheaper on
today's EVM because recovery is a 3,000 gas precompile and the signature is
65 bytes. Among the rows in this table, the lowest post-quantum
authorization cost is the experimental `ZKNOX_falcon8` row with a stored
subring key, at 350,307 gas. That verifier is experimental and unaudited.
Among the non-experimental post-quantum rows, ML-DSA-44 with a stored
expanded key is the lowest, at 556,805 gas. The older Falcon-512 verifier
stays near 3.73 million gas even with a stored compacted key. Sending the
expanded ML-DSA key on every operation adds hundreds of thousands of
calldata gas. These totals are not a full UserOperation fee.

Raw dump: [`results/erc4337_cost.json`](results/erc4337_cost.json).

### Previously published verification gas (not the numbers used above)

The measured table above is what this repository uses. The figures below
are earlier published claims from the implementers, kept for comparison.
They were **not** the inputs to the ERC-4337 table.

| Scheme | Implementation | Published gas | Conditions stated by the source |
| --- | --- | --- | --- |
| ML-DSA-44 | [Fireblocks `evm-ml-dsa-verifier`](https://github.com/fireblocks-labs/evm-ml-dsa-verifier) | 1,226,311 | `verify()` only; 2,420-byte FIPS 204 signature; expanded key stored as contract code; SHAKE-256 via a Keccak helper; excludes 21,000 base cost and calldata. Research code, not audited. |
| ML-DSA-44 / 65 / 87 | [ZKNox `ETHDILITHIUM` `mldsa-verity`](https://github.com/ZKNoxHQ/ETHDILITHIUM) | 465,544 / 567,401 / 789,859 direct; 475,850 / 583,264 / 818,235 via ERC-1967 proxy | Mean cold execution gas over 100 signed 32-byte digests; `verify(bytes,bytes32,bytes)`; Solidity 0.8.30, via IR, Osaka, 1M optimizer runs; expanded public keys in calldata. Experimental, not audited. |
| Falcon-512 | [ZKNox `ETHFALCON` `main`](https://github.com/ZKNoxHQ/ETHFALCON) | 3.8M NIST `ZKNOX_falcon.verify`; 1.4M EVM-friendly `ZKNOX_ethfalcon.verify` | `make bench` figures on compacted polynomials. README says decompressed / KAT inputs add 900K. Experimental, not audited. ETHFALCON replaces SHAKE with Keccak in the EVM-friendly variant, so those signatures are not interchangeable with NIST Falcon. |
| Falcon-512 / Falcon-1024 | ZKNox `ETHFALCON` `exp/pq-verifier-gas` | about 0.34M `ZKNOX_falcon8`; about 0.65M `ZKNOX_falcon1024` | Published branch README. This repository re-measured those verifiers against liboqs signatures; see the measured table. |
| Falcon-512 / Falcon-1024 | [Artem Martiukhin, HackMD](https://hackmd.io/@martiukhin/ryNa_6dbQx) | 344,168 Falcon-512; 645,502 Falcon-1024 | Author's harness, solc 0.8.30, via IR, 1,000,000 optimizer runs. Not measured in this repository. |

Older public reports of about 24M gas for a first Falcon Solidity verifier
and about 3.6M after Yul NTT work appear in
[ZKNoxHQ/NTT](https://github.com/ZKNoxHQ/NTT). Those are historical
implementation measurements, not a current lower bound.

No ML-DSA or Falcon verification precompile is live on Ethereum. Draft
precompile prices, where they exist, are proposals, not deployed gas costs.

Until you measure the contract you actually deploy, treat every verification
gas number above as belonging to that cited implementation and those cited
conditions.

### Other onchain constraints

1. **Canonical encoding.** FIPS 204 requires verifiers to reject ML-DSA public
   keys or signatures of the wrong length. A chain that accepts truncated or
   padded encodings is not implementing the standard.
2. **Hybrid authorization.** BrainBlox and Mythos both keep a classical key
   **and** require a post-quantum signature. That is a migration pattern, not
   a proof that the classical key is still safe after a quantum break.

liboqs is a prototyping library. It is the right tool for this comparison and
the wrong tool to embed in a production wallet without an independent review.

## Related work

These projects address nearby problems. Their published numbers are not
inputs to the tables in this repository.

- [Sonofmecury/pqc-blockchain-signatures](https://github.com/Sonofmecury/pqc-blockchain-signatures)
  compares ML-DSA, SLH-DSA, Falcon, and ECDSA for blockchain storage and
  performance.
- [LimeChain/FlyFlow](https://github.com/LimeChain/FlyFlow) integrates
  ZKNox Falcon and ML-DSA verifiers into an ERC-4337 account. Its README
  describes those upstream verifiers as audited. The ETHFALCON README used
  here still says the Falcon contracts are experimental and not audited.
- [Artem Martiukhin's HackMD note](https://hackmd.io/@martiukhin/ryNa_6dbQx)
  reports `ZKNOX_falcon8` verify gas of 344,168 and Falcon-1024 verify gas
  of 645,502, and argues that calldata bytes dominate after the 64 gas per
  byte floor.
- [ePrint 2026/3596](https://eprint.iacr.org/2026/3596) benchmarks ML-DSA,
  SLH-DSA, FN-DSA, and the NIST additional-signature candidates with
  liboqs.

## Web3 prototype (Phase 5)

`evm/src/MLDSAAccount.sol` is a minimal account whose `validateUserOp`
checks an ML-DSA-44 signature over a 32-byte `userOpHash`. The Foundry test
uses a real liboqs signature, accepts the valid case, and rejects a
tampered signature and a wrong hash. One measured `validateUserOp` call
cost 1,949,684 gas. That figure includes reading the 21,216-byte expanded
key from contract storage. It is not the same measurement as the verifier
call in the gas table.

Off-chain, liboqs verifies a short ML-DSA or Falcon signature in well under
a millisecond on this host. On-chain verification of the same schemes costs
hundreds of thousands of gas, and the older Falcon-512 verifier costs
millions. The signature bytes are an additional cost under EIP-2028 and
under the calldata floors.

## Reports and charts (Phase 4)

`python generate_report.py` reads the JSON dumps in `results/`, writes CSV
tables, regenerates the comparison charts, and writes
[`results/BENCHMARK_REPORT.md`](results/BENCHMARK_REPORT.md).

`python scripts/reproduce_all.py` re-runs the demo, tests, measurements,
and report generation. Use `--quick` for a shorter smoke run and
`--skip-foundry` when Foundry is not installed. `--quick` overwrites the
JSON dumps with lower iteration counts, so re-run the published commands
afterwards if you need the README tables.

![Signature sizes](results/charts/signature_sizes.png)

![Verification time](results/charts/verify_median_ms.png)

![Key generation time](results/charts/keygen_median_ms.png)

![Verification time by message size](results/charts/message_size_verify.png)

![On-chain verification gas](results/charts/onchain_verify_gas.png)

CSV exports: [`results/benchmark.csv`](results/benchmark.csv),
[`results/advanced_perf.csv`](results/advanced_perf.csv),
[`results/calldata.csv`](results/calldata.csv).

## Advanced performance (Phase 3)

`python -m pqsig.advanced_perf` times signing and verification for three
message sizes: 32 bytes, 1 KiB, and 1 MiB. Key generation is timed once per
scheme because it does not depend on the message. Each timing summary
includes mean, standard deviation, median, and nearest-rank p50/p95/p99.
The JSON dump also records CPU model, logical CPU count, memory, OS,
Python, and liboqs versions from the machine that ran the measurement.

`benchmark.py` is unchanged and still uses its original short message.

Measured with `python -m pqsig.advanced_perf --json-out results/advanced_perf.json`
on this host: Intel Xeon, 4 logical CPUs, Linux x86_64, Python 3.12.3,
liboqs 0.17.0. Iterations: 3 warmup, 40 keygen, 40 sign, 40 verify.
Raw dump: [`results/advanced_perf.json`](results/advanced_perf.json).

| Scheme | Message | Sign median ms | Sign stdev ms | Verify median ms | Verify stdev ms |
| --- | --- | ---: | ---: | ---: | ---: |
| ML-DSA-44 | 32 B | 0.082 | 0.084 | 0.039 | 0.013 |
| ML-DSA-44 | 1 KiB | 0.113 | 0.104 | 0.042 | 0.002 |
| ML-DSA-44 | 1 MiB | 4.195 | 0.134 | 4.010 | 0.192 |
| ML-DSA-65 | 32 B | 0.150 | 0.120 | 0.060 | 0.006 |
| ML-DSA-65 | 1 KiB | 0.151 | 0.057 | 0.065 | 0.011 |
| ML-DSA-65 | 1 MiB | 4.348 | 0.371 | 4.093 | 0.077 |
| ML-DSA-87 | 32 B | 0.187 | 0.113 | 0.089 | 0.014 |
| ML-DSA-87 | 1 KiB | 0.178 | 0.100 | 0.094 | 0.006 |
| ML-DSA-87 | 1 MiB | 4.316 | 0.144 | 4.122 | 0.080 |
| Falcon-512 | 32 B | 0.366 | 0.012 | 0.092 | 0.006 |
| Falcon-512 | 1 KiB | 0.380 | 0.079 | 0.095 | 0.008 |
| Falcon-512 | 1 MiB | 4.494 | 0.127 | 4.048 | 0.144 |
| Falcon-1024 | 32 B | 0.734 | 0.041 | 0.177 | 0.024 |
| Falcon-1024 | 1 KiB | 0.728 | 0.048 | 0.179 | 0.007 |
| Falcon-1024 | 1 MiB | 4.284 | 0.874 | 3.053 | 0.434 |

On this run, 32-byte and 1 KiB messages stayed in the sub-millisecond
range for signing and verification. A 1 MiB message moved every scheme to
about 3–4.5 ms, so message hashing dominated the lattice work. Falcon
key generation remained much slower than ML-DSA key generation: median
10.809 ms for Falcon-512 and 29.498 ms for Falcon-1024, against 0.036–
0.093 ms for the three ML-DSA parameter sets.

These timings are from one shared VM. Re-run the module on the machine
you care about before treating any number as portable.

```bash
python -m pqsig.advanced_perf --json-out results/advanced_perf.json
python -m pqsig.advanced_perf --skip-large --sign-iters 10 --verify-iters 10
```

## Benchmark engine (Phase 2)

`python -m pqsig.engine` runs key generation, signing, and verification
timings, records key and signature sizes and ops/s, and optionally runs the
existing peak-RSS memory measurement. `benchmark.py` and `memory.py` remain
available and unchanged in behaviour.

```bash
python -m pqsig.engine --json-out results/engine.json
python -m pqsig.engine --skip-memory --keygen-iters 20 --sign-iters 20 --verify-iters 20
```

## Security testing (Phase 1)

`tests/test_security_phase1.py` checks the liboqs-python wrapper for every
scheme in this repository: ML-DSA-44, ML-DSA-65, ML-DSA-87, Falcon-512,
and Falcon-1024.

What is tested:

- Public-key and secret-key lengths. ML-DSA lengths are checked against the
  FIPS 204 sizes. Falcon lengths are checked against the sizes reported by
  liboqs.
- 32 fresh keypairs per scheme are distinct, and neither key is all zero.
- Round-trip verification for a one-byte message, an all-zero message, an
  all-`0xFF` message, and a binary message containing every byte value.
  Empty and 256 KiB messages remain covered by the earlier tests.
- Two signatures of the same message both verify. The test does not require
  those signatures to be equal or unequal. In local probes, liboqs produced
  different signatures for the same message, which is consistent with
  hedged ML-DSA signing and randomized Falcon signing.
- Sampled single-bit signature flips, including the first, middle, and last
  bytes, are rejected. The default run flips the low bit of every signature
  byte. Flipping every signature bit is available with `PQSIG_STRESS=1`.
- Truncated, all-zero, random, empty, and non-zero-extended signatures are
  rejected. In this liboqs-python build those cases returned `False`. They
  did not raise.
- A trailing zero byte is also rejected unless it pads an unpadded Falcon
  signature exactly to the padded length (666 bytes for Falcon-512, 1280
  bytes for Falcon-1024). liboqs 0.17.0 accepts that zero-padded form.
  In plain terms, a shorter compressed Falcon signature can be extended
  with zero bytes to the padded length and still verify in this library.
  A non-zero pad of the same length is rejected. This is observed library
  behaviour, not a claim that the encoding is canonical, and not a break
  of the signature scheme. A chain that needs one signature to have one
  byte string should still reject the padded form.
- A signature from another key of the same scheme is rejected.
- Every single-bit flip of a short message is rejected, as are an appended
  byte, a removed byte, and a different message.
- 200 sign/verify cycles per scheme, reusing one key across distinct
  messages. `PQSIG_STRESS=1` raises that loop to 1000 cycles.

What is not claimed:

- These tests do not measure side channels, constant-time behaviour, or
  fault resistance.
- Passing them does not prove that ML-DSA or Falcon is secure.
- They test this liboqs-python build's observed accept/reject behaviour.
- Wycheproof ML-DSA verify vectors, NIST ACVP sample vectors, and the
  Falcon round-3 KAT check are covered below.

## NIST validation (Phase 6)

NIST’s PQC page, updated 14 December 2026, lists FIPS 204 (ML-DSA) as a
published standard. Falcon remains selected for ongoing standardization as
FN-DSA. FIPS 206 was not listed as published.

`python scripts/run_wycheproof_mldsa.py` runs the C2SP Wycheproof ML-DSA
verify vectors pinned in `third_party/wycheproof/`. On this run liboqs
matched every vector: 180 for ML-DSA-44, 210 for ML-DSA-65, and 241 for
ML-DSA-87. Wycheproof has no Falcon verify vectors.

`python scripts/run_nist_acvp_mldsa.py` checks the NIST ACVP FIPS 204 sample
vectors in `third_party/nist/acvp/`. Public liboqs verify matched 45/45
external pure sigVer cases. Exported internal symbols matched 75/75 key
generation cases and 180/180 deterministic signature generation cases.
Hedged signature generation was not compared, because it draws a fresh
random seed. Details are in `results/nist_acvp_mldsa.json`.

`python scripts/run_falcon_kat.py` converts each Falcon round-3 KAT signed
message to the liboqs detached form and then calls liboqs verify. The KAT
`sm` layout is the one read by the reference `crypto_sign_open`: a 2-byte
big-endian signature length that includes the header byte, a 40-byte nonce,
the message, and a signature whose header is `0x29` or `0x2a`. The detached
form is the liboqs header `0x39` or `0x3a`, then the same nonce, then the
same compressed signature bytes. On this run liboqs accepted 100/100
Falcon-512 records and 100/100 Falcon-1024 records. A one-byte mutation of
each converted signature was rejected, 100/100 for each parameter set.
Details are in `results/falcon_kat.json`.

Cases whose public key has the FIPS length were also mapped onto the
vendored on-chain verifiers, including non-empty contexts and wrong-length
signatures. A revert is counted as rejection. On this run 619 cases
matched. The 12 remaining cases have a short or long FIPS public key, which
the published expansion helper cannot turn into the verifier key format.
See [`docs/TECHNICAL_REPORT.md`](docs/TECHNICAL_REPORT.md).

Cross-scheme key and signature mismatches, wrong-length public keys, and
the earlier tamper cases remain in `tests/test_signatures.py` and
`tests/test_robustness.py`.

## Tests, robustness, and CI

`pytest` covers:

- round-trip sign/verify for every parameter set
- tampered messages and signatures
- wrong public keys, truncated signatures, empty messages
- wrong-length public keys, which liboqs-python rejects with `ValueError`
- malformed inputs: empty signatures, random signatures, random public keys,
  trailing non-zero signature bytes, oversized public keys
- Falcon zero-padding up to the padded signature length, which liboqs
  0.17.0 accepts
- large messages (256 KiB)
- cross-parameter-set mismatches, which must fail cleanly rather than crash

GitHub Actions workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml)
installs a compiler, CMake, and OpenSSL headers, installs
`liboqs-python==0.17.0`, imports liboqs (building it on first use), runs
`demo.py`, and runs `pytest`. The required matrix is Ubuntu with Python
3.10, 3.11, 3.12, and 3.13. A separate Foundry job generates liboqs
fixtures and checks that the vendored verifiers accept those signatures and
reject tampered ones.

The workflow does not run a macOS job. Earlier macOS jobs were cancelled
because a hosted runner was not acquired, and a cancelled job still marked
the workflow failed even with `continue-on-error`. This README does not
claim that macOS is verified.

## Project layout

```
demo.py              # keygen / sign / verify / tamper demo
benchmark.py         # sizes, timings, percentiles, throughput
memory.py            # tracemalloc + process RSS measurements
calldata_cost.py     # EIP-2028, EIP-7623, and EIP-7976 calldata prices
onchain_gas.py       # Foundry gas measurement for vendored verifiers
erc4337_cost.py      # calldata gas + verification gas model
scripts/             # liboqs fixture generation and ML-DSA key expansion
evm/                 # Foundry tests for the vendored verifiers
third_party/         # pinned copies of published verifiers and licenses
pqsig/               # scheme metadata, stats, calldata, engine, advanced performance
tests/               # pytest round-trip, negative, robustness, Phase 1 and Phase 3 cases
CHANGELOG.md         # phase-by-phase change log
generate_report.py   # CSV, charts, and Markdown benchmark report
results/             # JSON dumps, CSV tables, charts, and the generated report
requirements.txt     # liboqs-python==0.17.0, pytest, matplotlib
.github/workflows/   # CI
```

## License

MIT. See [LICENSE](LICENSE).
