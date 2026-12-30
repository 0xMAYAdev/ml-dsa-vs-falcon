# v1.1.0

Falcon round-3 KAT records are converted from the reference attached
signed-message format to the liboqs detached format, then verified.

- The conversion follows `crypto_sign_open` in the round-3 reference
  `nist.c`. The 2-byte signature length includes the header byte. The
  nonce is the 40 bytes after that length field.
- The detached signature is the liboqs header `0x39` or `0x3a`, the same
  nonce, and the same compressed signature bytes.
- liboqs accepted 100/100 Falcon-512 records and 100/100 Falcon-1024
  records.
- A one-byte mutation of each converted signature was rejected, 100/100
  for each parameter set.

The earlier v1.0.0 note that liboqs rejected those KAT records came from
passing the attached signature to a detached verifier. That was a format
mismatch, not a failed signature check.

# v1.0.0

This release records a liboqs 0.17.0 comparison of ML-DSA and Falcon, with
the measurement scripts, result dumps, and verifier tests in the repository.

## Findings from the recorded dumps

- ML-DSA signature lengths are fixed: 2420, 3309, and 4627 bytes.
- On the recorded benchmark, Falcon-512 signatures had median length 655
  bytes and Falcon-1024 signatures had median length 1271 bytes.
- Median verify times on that run were 0.037 ms for ML-DSA-44 and 0.086 ms
  for Falcon-512. These timings are from one shared VM.
- Five independent benchmark processes are stored under `results/multirun/`.
- Vendored verifier median gas: ML-DSA-44 518373, eight-lane Falcon-512
  336175, Falcon-1024 646597. The original Falcon-512 verifier median was
  3719803 gas.
- Wycheproof ML-DSA verify: 180, 210, and 241 vectors matched liboqs.
- NIST ACVP sample vectors: public verify 45/45, key generation 75/75,
  deterministic signing 180/180.

## Limits

The repository does not implement ML-DSA or Falcon. It does not claim a
security proof, a side-channel result, or a portable timing. GitHub Pages
was not enabled at release time.
