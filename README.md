# ML-DSA vs Falcon

[![CI](https://github.com/0xMAYAdev/ml-dsa-vs-falcon/actions/workflows/ci.yml/badge.svg)](https://github.com/0xMAYAdev/ml-dsa-vs-falcon/actions/workflows/ci.yml)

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
pytest -q
```

`demo.py` exits 0 only if every scheme verifies a real signature and rejects
both a tampered message and a tampered signature.

`benchmark.py` defaults to 5 warmup rounds, 100 key generations, 200
signatures, and 200 verifications per parameter set. Override with
`--keygen-iters`, `--sign-iters`, `--verify-iters`, and `--warmup`.

## Data sizes

The size numbers below come from running the included `benchmark.py` in this
environment. They are **not** copied from a datasheet.

Measured with `python benchmark.py --json-out results/benchmark.json` on
Linux x86_64, Python 3.12.3, liboqs-python 0.17.0, liboqs 0.17.0.
Iterations: 5 warmup, 100 keygen, 200 sign, 200 verify. Message length: 34
bytes. The raw dump is in [`results/benchmark.json`](results/benchmark.json).

| Scheme | NIST level | Public key | Secret key | Signature min | Signature max | Signature mean | Signature median | Library max sig |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ML-DSA-44 | 2 | 1312 | 2560 | 2420 | 2420 | 2420.0 | 2420.0 | 2420 |
| ML-DSA-65 | 3 | 1952 | 4032 | 3309 | 3309 | 3309.0 | 3309.0 | 3309 |
| ML-DSA-87 | 5 | 2592 | 4896 | 4627 | 4627 | 4627.0 | 4627.0 | 4627 |
| Falcon-512 | 1 | 897 | 1281 | 650 | 661 | 655.2 | 655.0 | 752 |
| Falcon-1024 | 5 | 1793 | 2305 | 1264 | 1280 | 1270.6 | 1271.0 | 1462 |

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
| ML-DSA-44 | keygen | 0.047 | 0.034 | 0.034 | 0.047 | 0.396 | 21197.3 | 29252.2 |
| ML-DSA-44 | sign | 0.104 | 0.081 | 0.079 | 0.247 | 0.418 | 9640.1 | 12407.6 |
| ML-DSA-44 | verify | 0.031 | 0.030 | 0.030 | 0.034 | 0.052 | 32718.1 | 33428.6 |
| ML-DSA-65 | keygen | 0.051 | 0.053 | 0.053 | 0.056 | 0.066 | 19606.0 | 18867.9 |
| ML-DSA-65 | sign | 0.179 | 0.135 | 0.135 | 0.385 | 0.886 | 5583.0 | 7418.2 |
| ML-DSA-65 | verify | 0.060 | 0.061 | 0.061 | 0.067 | 0.084 | 16804.0 | 16273.8 |
| ML-DSA-87 | keygen | 0.096 | 0.095 | 0.095 | 0.113 | 0.171 | 10399.1 | 10487.9 |
| ML-DSA-87 | sign | 0.211 | 0.162 | 0.162 | 0.451 | 0.760 | 4730.7 | 6170.9 |
| ML-DSA-87 | verify | 0.115 | 0.092 | 0.092 | 0.126 | 0.458 | 8682.0 | 10906.3 |
| Falcon-512 | keygen | 12.549 | 11.472 | 11.415 | 19.637 | 29.837 | 79.7 | 87.2 |
| Falcon-512 | sign | 0.321 | 0.297 | 0.297 | 0.394 | 0.522 | 3114.5 | 3369.0 |
| Falcon-512 | verify | 0.073 | 0.065 | 0.065 | 0.083 | 0.226 | 13619.4 | 15313.6 |
| Falcon-1024 | keygen | 28.053 | 26.291 | 26.178 | 45.540 | 56.092 | 35.6 | 38.0 |
| Falcon-1024 | sign | 0.737 | 0.722 | 0.722 | 0.974 | 2.444 | 1356.0 | 1385.4 |
| Falcon-1024 | verify | 0.172 | 0.177 | 0.177 | 0.194 | 0.211 | 5819.2 | 5654.1 |

In this run, ML-DSA-44 key generation had a 0.034 ms median and a 0.396 ms
p99, which pulled the mean to 0.047 ms. That is measurement noise on a shared
VM, not a property of the algorithm. Re-run the script on the machine you
care about before treating any timing as portable.

Falcon key generation is much slower than ML-DSA key generation in this
library. Signing and verification are closer, and verification is the
operation an onchain checker would repeat.

## Memory usage

`memory.py` measures each scheme and operation in a fresh subprocess. After
importing liboqs and doing one warmup keygen/sign/verify, it records a
baseline, repeats the chosen operation 20 times, and reports:

- **tracemalloc peak**: peak Python-heap allocations during the measured
  loop. This **does not** see allocations made inside native liboqs C code.
- **VmRSS / VmHWM**: process resident set and high-water mark from
  `/proc/self/status` on Linux. These **do** include native allocations, but
  they are process-wide and noisy. A zero delta means RSS did not grow at
  1 KiB resolution after warmup; it does **not** mean the operation uses no
  memory.
- **ru_maxrss**: process peak RSS from `resource.getrusage`. Same caveats as
  VmHWM.

The table reports medians across 5 subprocess trials.

Measured with `python memory.py --json-out results/memory.json` on the same
host and library versions as the benchmark. Raw dump:
[`results/memory.json`](results/memory.json).

| Scheme | Op | tracemalloc peak (bytes) | VmRSS after (KiB) | VmHWM after (KiB) | VmRSS delta (KiB) | VmHWM delta (KiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| ML-DSA-44 | keygen | 11282 | 25332 | 25332 | 0 | 0 |
| ML-DSA-44 | sign | 14185 | 25380 | 25380 | 0 | 0 |
| ML-DSA-44 | verify | 14300 | 25336 | 25336 | 0 | 0 |
| ML-DSA-65 | keygen | 15506 | 25372 | 25372 | 0 | 0 |
| ML-DSA-65 | sign | 16852 | 25432 | 25432 | 0 | 0 |
| ML-DSA-65 | verify | 15829 | 25436 | 25436 | 0 | 0 |
| ML-DSA-87 | keygen | 18514 | 25396 | 25396 | 0 | 0 |
| ML-DSA-87 | sign | 20806 | 25376 | 25376 | 0 | 0 |
| ML-DSA-87 | verify | 17787 | 25400 | 25400 | 0 | 0 |
| Falcon-512 | keygen | 7893 | 25512 | 25512 | 0 | 0 |
| Falcon-512 | sign | 8992 | 25504 | 25504 | 0 | 0 |
| Falcon-512 | verify | 12119 | 25508 | 25508 | 0 | 0 |
| Falcon-1024 | keygen | 11734 | 25556 | 25556 | 0 | 0 |
| Falcon-1024 | sign | 10937 | 25544 | 25544 | 0 | 0 |
| Falcon-1024 | verify | 13630 | 25544 | 25544 | 0 | 0 |

In this run, repeating keygen, sign, or verify after warmup did not raise
process RSS or the high-water mark. The ~25 MiB RSS figures are the whole
Python + liboqs process, not the working set of one signature. The
tracemalloc peaks are only the Python objects created around the liboqs
call. Neither column is a substitute for a native allocator profile of
liboqs itself.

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
non-zero bytes, and prices them with the post-Istanbul
[EIP-2028](https://eips.ethereum.org/EIPS/eip-2028) rule:

- 4 gas per `0x00` byte
- 16 gas per non-zero byte

That cost is exact for the bytes that were generated. It is **not** a full
transaction cost. It excludes the 21,000 gas base cost, ABI encoding of
`bytes` arguments (offset and length words), and any later calldata floor.

Measured with `python calldata_cost.py --json-out results/calldata.json`,
40 signatures per scheme. Public-key gas is for the one generated public key
in that run; signature gas varies with the zero-byte count, and for Falcon
also with signature length. Raw dump:
[`results/calldata.json`](results/calldata.json).

| Scheme | Public key bytes | Public key zero / nonzero | Public key gas | Signature gas min | Signature gas median | Signature gas max | Public key + signature gas median |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| ML-DSA-44 | 1312 | 4 / 1308 | 20944 | 38108 | 38396 | 38624 | 59340 |
| ML-DSA-65 | 1952 | 6 / 1946 | 31160 | 52416 | 52584 | 52824 | 83744 |
| ML-DSA-87 | 2592 | 11 / 2581 | 41340 | 73408 | 73600 | 73732 | 114940 |
| Falcon-512 | 897 | 5 / 892 | 14292 | 10416 | 10468 | 10560 | 24760 |
| Falcon-1024 | 1793 | 4 / 1789 | 28640 | 20196 | 20314 | 20404 | 48954 |

If the public key is already stored by the account, only the signature
calldata is paid on each verification. If the key travels with the
transaction, add the public-key column.

Two later Ethereum rules can change the bill for some transactions:

- [EIP-7623](https://eips.ethereum.org/EIPS/eip-7623) adds a calldata floor.
  A transaction that spends little on EVM execution can pay 10 gas per zero
  byte and 40 gas per non-zero byte instead of 4 / 16. A verifier that burns
  hundreds of thousands of execution gas usually stays on the 4 / 16 rate.
- [EIP-7976](https://eips.ethereum.org/EIPS/eip-7976) proposes raising that
  floor to 64 gas per calldata byte. As of the EIP page fetched for this
  README, that proposal was still in Last Call, not a claim about current
  mainnet pricing.

### Full verification gas (not measured here)

This repository does **not** deploy a Solidity verifier and does **not**
measure EVM execution gas. Full onchain verification cost is
implementation-specific: it depends on the Solidity or Yul code, the hash
function (SHAKE versus Keccak), whether the public key is expanded onchain
or supplied already expanded, the compiler and optimizer, and the EVM
version.

Published figures from the implementers, **not re-measured here**:

| Scheme | Implementation | Published gas | Conditions stated by the source |
| --- | --- | --- | --- |
| ML-DSA-44 | [Fireblocks `evm-ml-dsa-verifier`](https://github.com/fireblocks-labs/evm-ml-dsa-verifier) | 1,226,311 | `verify()` only; 2,420-byte FIPS 204 signature; expanded key stored as contract code; SHAKE-256 via a Keccak helper; excludes 21,000 base cost and calldata. Research code, not audited. |
| ML-DSA-44 / 65 / 87 | [ZKNox `ETHDILITHIUM` `mldsa-verity`](https://github.com/ZKNoxHQ/ETHDILITHIUM) | 465,544 / 567,401 / 789,859 direct; 475,850 / 583,264 / 818,235 via ERC-1967 proxy | Mean cold execution gas over 100 signed 32-byte digests; `verify(bytes,bytes32,bytes)`; Solidity 0.8.30, via IR, Osaka, 1M optimizer runs; expanded public keys in calldata. Experimental, not audited. |
| Falcon-512 | [ZKNox `ETHFALCON` `main`](https://github.com/ZKNoxHQ/ETHFALCON) | 3.8M NIST `ZKNOX_falcon.verify`; 1.4M EVM-friendly `ZKNOX_ethfalcon.verify` | `make bench` figures on compacted polynomials. README says decompressed / KAT inputs add 900K. Experimental, not audited. ETHFALCON replaces SHAKE with Keccak in the EVM-friendly variant, so those signatures are not interchangeable with NIST Falcon. |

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

## Tests, robustness, and CI

`pytest` covers:

- round-trip sign/verify for every parameter set
- tampered messages and signatures
- wrong public keys, truncated signatures, empty messages
- wrong-length public keys, which liboqs-python rejects with `ValueError`
- malformed inputs: empty signatures, random signatures, random public keys,
  trailing signature bytes, oversized public keys
- large messages (256 KiB)
- cross-parameter-set mismatches, which must fail cleanly rather than crash

GitHub Actions workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml)
installs a compiler, CMake, and OpenSSL headers, installs
`liboqs-python==0.17.0`, imports liboqs (building it on first use), runs
`demo.py`, and runs `pytest`. The matrix is Ubuntu with Python 3.10, 3.11,
3.12, and 3.13, plus macOS with Python 3.12.

## Project layout

```
demo.py              # keygen / sign / verify / tamper demo
benchmark.py         # sizes, timings, percentiles, throughput
memory.py            # tracemalloc + process RSS measurements
calldata_cost.py     # EIP-2028 calldata gas from real byte arrays
pqsig/               # scheme metadata, stats, calldata helpers
tests/               # pytest round-trip, negative, and robustness cases
results/             # JSON dumps from the measurement scripts
requirements.txt     # liboqs-python==0.17.0, pytest
.github/workflows/   # CI
```

## License

MIT. See [LICENSE](LICENSE).
