# Changelog

## Phase 1 — Security testing

- Added `tests/test_security_phase1.py` for key freshness, varied messages,
  sampled signature and message bit flips, malformed signatures, and
  repeated sign/verify cycles.
- Documented observed liboqs-python behaviour: the malformed signature
  cases in that file returned `False` rather than raising. Wrong-length
  public keys still raise `ValueError`, as the earlier tests already check.
- Added a README section that states what Phase 1 tests and what it does
  not claim.
