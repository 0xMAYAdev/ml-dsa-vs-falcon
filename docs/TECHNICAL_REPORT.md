# Technical report

This report records what was measured in this repository. It does not
replace the README tables. Numbers belong to the host, compiler, and
library versions named in the JSON dumps.

## Scope

The code compares ML-DSA (FIPS 204) and Falcon / FN-DSA using liboqs
0.17.0. It does not implement either signature scheme.

NIST status, from the NIST PQC page updated 14 December 2026:

- FIPS 204, ML-DSA, was published in August 2024.
- Falcon was selected for ongoing standardization as FN-DSA. FIPS 206 was
  not listed as published on that page.

## Security tests

Phase 1 checks observed liboqs-python accept/reject behaviour. Those tests
are not a proof of security and are not a side-channel evaluation.

One observed encoding fact: liboqs 0.17.0 Falcon verify accepts an
unpadded signature that has been padded with trailing zero bytes up to the
padded length, 666 bytes for Falcon-512 and 1280 bytes for Falcon-1024. A
non-zero trailing byte is rejected.

In plain terms: liboqs normally returns a shorter compressed Falcon
signature. If that signature is extended with zero bytes until it is
exactly the padded length, this library still accepts it. That is
observed liboqs 0.17.0 behaviour, not a break of the signature scheme.
The extra bytes are zeros, and a non-zero pad of the same length is
rejected. It is still a canonical-encoding issue for a chain or wallet
that must treat one signature as one byte string. This repository records
the behaviour. It does not treat the padded form as the encoding to
publish.

## Performance

`benchmark.py`, `memory.py`, `pqsig.engine`, and `pqsig.advanced_perf`
record sizes, timings, and peak RSS. The 1 MiB message-size run moved
signing and verification to about 3–4.5 ms, where hashing the message
dominated the lattice work.

## On-chain verification

Gas is reported only after a Foundry run accepted a real liboqs signature
and rejected a tampered signature and a wrong message.

The pinned ETHDILITHIUM commit `5013754f621833f1aaf7c2dd40cffb5dd363bf76`
already includes:

- `76eb9c4`, 3 December 2026, strict `||z||_inf < gamma1 - beta`
- `f04d3ed`, 13 December 2026, public-key length checks

The later tip `eb194b8` did not change the `src/` files used here.

ETHFALCON `main` at `70ba38a` provides the older Falcon-512 verifier.
Branch `exp/pq-verifier-gas` at `78e591f` provides `ZKNOX_falcon8` and
`ZKNOX_falcon1024`. Those verifiers use NIST SHAKE256. They take the public
key in a subring form. This repository converts liboqs NIST keys with the
published helpers and then measures `verify`.

Measured medians from 3 liboqs samples:

| Verifier | Median gas |
| --- | ---: |
| ML-DSA-44 | 518,373 |
| ML-DSA-65 | 670,381 |
| ML-DSA-87 | 1,043,946 |
| Falcon-512 `ZKNOX_falcon` | 3,719,803 |
| Falcon-512 `ZKNOX_falcon8` | 336,175 |
| Falcon-1024 `ZKNOX_falcon1024` | 646,597 |

## ERC-4337 prototype

`evm/src/MLDSAAccount.sol` is a minimal account. `validateUserOp` asks the
vendored `ZKNOX_dilithium` verifier to check an ML-DSA-44 signature over a
32-byte `userOpHash`. The Foundry test uses a real liboqs signature:
the valid case returns 0, a tampered signature returns 1, and a wrong
hash returns 1. One confirmation run of `validateUserOp` cost 1,949,764
gas. That figure includes reading the 21,216-byte expanded key from
contract storage. It is not the verifier-only gas in the table above.
This is an experimental prototype, not a full EntryPoint integration.

## Calldata

Three prices are reported for the same bytes:

- EIP-2028: 4 gas per zero byte, 16 gas per non-zero byte
- EIP-7623 floor: 10 / 40, live on mainnet since Pectra, 7 May 2025
- EIP-7976 floor: 64 gas per byte, live on Sepolia and Hoodi as of
  29 December 2026, scheduled for mainnet on 26 January 2027

A verifier that spends hundreds of thousands of execution gas usually pays
the 4 / 16 rate. The floor is still the minimum the transaction must cover.

## Wycheproof

C2SP Wycheproof ML-DSA verify vectors from commit
`20b256949ea8f21a11375619b1825027ca0668bd` were run against liboqs:

- ML-DSA-44: 180/180 matched
- ML-DSA-65: 210/210 matched
- ML-DSA-87: 241/241 matched

Wycheproof has no Falcon verify vectors.

Cases whose public key has the FIPS length were mapped onto the vendored
on-chain verifiers, including non-empty contexts and wrong-length
signatures. A verifier revert is counted as rejection. This run mapped 619
cases with 0 disagreements. The 12 unmapped cases have a public key whose
length is not the FIPS encoding, so the published expansion helper cannot
produce the verifier key format.

## Responsible disclosure

No Wycheproof disagreement was found in this run. If a later run finds a
verifier bug, the details should be reported privately before they are
published.
