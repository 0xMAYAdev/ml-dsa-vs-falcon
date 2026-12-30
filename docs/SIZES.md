# Key and signature sizes

These lengths are the encoded sizes used by the standards and by liboqs
0.17.0. The test suite checks that liboqs reports the same public-key,
secret-key, and maximum signature lengths.

## ML-DSA

Source: NIST FIPS 204, Table 2, and the liboqs 0.17.0 headers
`OQS_SIG_ml_dsa_*_length_*`.

| Parameter set | Public key | Secret key | Signature |
| --- | ---: | ---: | ---: |
| ML-DSA-44 | 1312 | 2560 | 2420 |
| ML-DSA-65 | 1952 | 4032 | 3309 |
| ML-DSA-87 | 2592 | 4896 | 4627 |

FIPS 204 signature lengths are fixed. A liboqs ML-DSA signature in this
repository has exactly the length in the table.

## Falcon, unpadded

Source for the public-key and secret-key lengths: the Falcon round-3
submission `api.h` values `CRYPTO_PUBLICKEYBYTES` and
`CRYPTO_SECRETKEYBYTES`, which match liboqs 0.17.0. The maximum detached
signature length is the liboqs 0.17.0 value `length_signature`. The
submission NIST API constant `CRYPTO_BYTES` is a different quantity: it
is the maximum signed-message overhead for that API (690 for Falcon-512
and 1330 for Falcon-1024), not the liboqs detached-signature maximum.

| Parameter set | Public key | Secret key | liboqs maximum detached signature |
| --- | ---: | ---: | ---: |
| Falcon-512 | 897 | 1281 | 752 |
| Falcon-1024 | 1793 | 2305 | 1462 |

Falcon signatures are variable length. The measured min, max, mean, and
median are in `results/benchmark.json`.

The round-3 KAT files store an attached signed message. Its signature
header is `0x20 + logn`. liboqs 0.17.0 detached signatures use header
`0x30 + logn` followed by the 40-byte nonce. `scripts/run_falcon_kat.py`
converts the KAT records to that detached form. The counts are in
`results/falcon_kat.json`.

## Falcon, padded

Source: liboqs 0.17.0 identifiers `Falcon-padded-512` and
`Falcon-padded-1024`. The padded signature lengths are fixed.

| Parameter set | Public key | Secret key | Signature |
| --- | ---: | ---: | ---: |
| Falcon-padded-512 | 897 | 1281 | 666 |
| Falcon-padded-1024 | 1793 | 2305 | 1280 |

Padded measurements are in `results/falcon_padded.json`. They are not
part of the unpadded comparison table.
