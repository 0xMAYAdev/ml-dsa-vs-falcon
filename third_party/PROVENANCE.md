# Vendored verifier provenance

These trees are pinned copies of published verifier sources. They are not
rewritten implementations. Local files outside `third_party/` only deploy
the contracts, convert encodings with the publishers' own helpers, and
measure gas.

## ZKNoxHQ/ETHDILITHIUM

- URL: https://github.com/ZKNoxHQ/ETHDILITHIUM
- Commit: `5013754f621833f1aaf7c2dd40cffb5dd363bf76`
- License: MIT, copyright 2025 ZKNoxHQ (`ETHDILITHIUM/LICENSE`)
- Used contracts: `ZKNOX_dilithium`, `ZKNOX_dilithium65`, `ZKNOX_dilithium87`
- Helper runtime: `test/f1600_170.hex`
- Key expansion helpers: `js/utils_mldsa.js`, `js/mldsa65.js`, `js/mldsa87.js`, `js/ntt_mldsa.js`

## ZKNoxHQ/ETHFALCON

- URL: https://github.com/ZKNoxHQ/ETHFALCON
- Commit: `70ba38a006fd1d4b7cb916cdc6cc13b898fe02a3` (`main`)
- License: MIT, copyright 2025 ZKNOX (`ETHFALCON/LICENSE.txt`)
- Used contract: `ZKNOX_falcon` (NIST SHAKE256 hash-to-point)
- Encoding helpers used only to bridge liboqs bytes into the verifier's compacted inputs: `ZKNOX_falcon_encodings.sol`, `ZKNOX_falcon_utils.sol`, `ZKNOX_NTT_falcon.sol`
- Falcon-1024 is not in this `main` commit.

## ZKNoxHQ/ETHFALCON experimental eight-lane verifiers

- URL: https://github.com/ZKNoxHQ/ETHFALCON
- Branch: `exp/pq-verifier-gas`
- Commit: `78e591fdd04c434cd73e4a4e311fcbf8868b5819`
- License: MIT, copyright 2025 ZKNOX (`ETHFALCON-exp/LICENSE.txt`)
- Used contracts: `ZKNOX_falcon8`, `ZKNOX_falcon1024`
- Helper runtime: `test/f1600_zknox.hex`
- Key conversion helpers: `pythonref/replay.py`, `pythonref/sched.py`, `pythonref/sched512.py`, `pythonref/sched1024.py`, `pythonref/encoding.py`
- These verifiers take the public key in the published subring form. liboqs NIST keys are converted with those helpers before `verify`.

## C2SP Wycheproof ML-DSA verify vectors

- URL: https://github.com/C2SP/wycheproof
- Commit: `20b256949ea8f21a11375619b1825027ca0668bd`
- Files: `testvectors_v1/mldsa_{44,65,87}_verify_test.json`
- Wycheproof has no Falcon verify vectors.

## ZKNOXHQ/InterfaceVerifier

- URL: https://github.com/ZKNOXHQ/InterfaceVerifier
- Commit: `5ec0596c7fad2fcdde8bdb2dd50565858c84007c` (the revision pinned by ETHDILITHIUM)
- License: MIT (`InterfaceVerifier/LICENSE`)

## 0xsequence/sstore2

- URL: https://github.com/0xsequence/sstore2
- Commit: `0a28fe61b6e81de9a05b462a24b9f4ba8c70d5b7` (the revision pinned by ETHDILITHIUM)
- License: MIT (`sstore2/LICENSE.md`)
- Required because `ZKNOX_falcon` imports SSTORE2. The measurement calls `verify`, not `setKey`.
