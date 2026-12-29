# ML-DSA vs Falcon

A small, runnable comparison of two lattice-based post-quantum signature
schemes:

- **ML-DSA** (formerly CRYSTALS-Dilithium), specified in NIST **FIPS 204**
- **Falcon**, selected by NIST for standardization as **FN-DSA** (FIPS 206)

The code does **not** implement either scheme. Key generation, signing, and
verification all go through **liboqs 0.17.0** via **liboqs-python 0.17.0**.

This repository is aimed at Web3 / Ethereum developers who need the practical
trade-offs: sizes, speed, implementation complexity, and what those numbers
mean if a signature has to be checked onchain.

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
python benchmark.py
pytest -q
```

`demo.py` exits 0 only if every scheme verifies a real signature and rejects
both a tampered message and a tampered signature.

`benchmark.py` defaults to 3 warmup rounds, 40 key generations, 80 signatures,
and 80 verifications per parameter set. Override with `--keygen-iters`,
`--sign-iters`, `--verify-iters`, and `--warmup`. Write the full measurement
dump with `--json-out results.json`.

## Comparison table

The numbers below come from running the included `benchmark.py` in this
environment. They are **not** copied from a datasheet. Re-run the script on
your machine before treating the timings as portable.

Measured with `python benchmark.py --json-out results/benchmark.json` on
Linux x86_64, Python 3.12.3, liboqs-python 0.17.0, liboqs 0.17.0.
Iterations: 3 warmup, 40 keygen, 80 sign, 80 verify. Message length: 34 bytes.
The raw dump is in [`results/benchmark.json`](results/benchmark.json).

| Scheme | NIST level | Public key | Secret key | Signature (observed) | Library max sig |
| --- | ---: | ---: | ---: | --- | ---: |
| ML-DSA-44 | 2 | 1312 | 2560 | 2420 (fixed) | 2420 |
| ML-DSA-65 | 3 | 1952 | 4032 | 3309 (fixed) | 3309 |
| ML-DSA-87 | 5 | 2592 | 4896 | 4627 (fixed) | 4627 |
| Falcon-512 | 1 | 897 | 1281 | 650–660 (mean 655.1, median 655.0) | 752 |
| Falcon-1024 | 5 | 1793 | 2305 | 1263–1280 (mean 1270.7, median 1270.5) | 1462 |

| Scheme | Keygen mean | Keygen median | Sign mean | Sign median | Verify mean | Verify median |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ML-DSA-44 | 0.036 | 0.031 | 0.101 | 0.083 | 0.037 | 0.038 |
| ML-DSA-65 | 0.560 | 0.056 | 0.262 | 0.134 | 0.061 | 0.058 |
| ML-DSA-87 | 0.136 | 0.088 | 0.366 | 0.172 | 0.098 | 0.098 |
| Falcon-512 | 14.741 | 10.529 | 0.353 | 0.340 | 0.085 | 0.081 |
| Falcon-1024 | 34.258 | 30.747 | 0.804 | 0.786 | 0.169 | 0.183 |

Sizes are bytes. Timings are milliseconds. Falcon signatures are
variable-length, so the table reports the observed min/max as well as the
library maximum. Shared-VM noise can inflate the mean, so both mean and
median are shown. In this run, one ML-DSA-65 key generation took 20.221 ms
against a 0.056 ms median, which is why that mean sits well above the median.

FIPS 204 fixes ML-DSA sizes at:

| Parameter set | Private key | Public key | Signature |
| --- | ---: | ---: | ---: |
| ML-DSA-44 | 2560 | 1312 | 2420 |
| ML-DSA-65 | 4032 | 1952 | 3309 |
| ML-DSA-87 | 4896 | 2592 | 4627 |

The Falcon submission reports public keys of 897 bytes (Falcon-512) and 1793
bytes (Falcon-1024), and padded signature lengths of 666 and 1280 bytes.
liboqs’s unpadded `Falcon-512` / `Falcon-1024` identifiers expose a larger
**maximum** signature length; the benchmark records the actual encoded length
returned by the library.

NIST security categories are **not** the same across the smallest parameter
sets: liboqs lists Falcon-512 as category 1 and ML-DSA-44 as category 2. A
closer category-5 comparison is Falcon-1024 versus ML-DSA-87.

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

What the verifier pays for:

1. **Calldata.** The signature and usually the public key travel with the
   transaction or UserOperation. Falcon’s shorter signatures are attractive
   here. ML-DSA-44 already costs 2420 signature bytes plus a 1312-byte public
   key if the key is not stored separately.
2. **Compute.** Lattice verification is far more expensive than `ecrecover`.
   Published gas numbers vary by implementation, hash function, and whether
   the public key is expanded onchain; treat any single gas figure as
   implementation-specific until you measure the contract you actually deploy.
3. **Canonical encoding.** FIPS 204 requires verifiers to reject ML-DSA public
   keys or signatures of the wrong length. A chain that accepts truncated or
   padded encodings is not implementing the standard.
4. **Hybrid authorization.** BrainBlox and Mythos both keep a classical key
   **and** require a post-quantum signature. That is a migration pattern, not
   a proof that the classical key is still safe after a quantum break.

liboqs is a prototyping library. It is the right tool for this comparison and
the wrong tool to embed in a production wallet without an independent review.

## Project layout

```
demo.py           # keygen / sign / verify / tamper demo
benchmark.py      # sizes + mean/median timings
pqsig/schemes.py  # scheme list and liboqs metadata helpers
tests/            # pytest round-trip and negative cases
requirements.txt  # liboqs-python==0.17.0, pytest
```

## License

MIT. See [LICENSE](LICENSE).
