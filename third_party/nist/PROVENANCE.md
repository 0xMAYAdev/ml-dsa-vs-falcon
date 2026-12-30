# NIST validation inputs

These files are copied unchanged from the cited sources. They are inputs to
`scripts/run_nist_acvp_mldsa.py` and `scripts/run_falcon_kat.py`.

## ML-DSA ACVP

Source repository: https://github.com/usnistgov/ACVP-Server

Files, from `gen-val/json-files` on `master`, fetched 30 December 2026:

| Local file | Upstream path | SHA-256 |
| --- | --- | --- |
| `acvp/ML-DSA-keyGen-FIPS204-internalProjection.json` | `ML-DSA-keyGen-FIPS204/internalProjection.json` | `d4f2771fcb883f8cb77503b6e10416b0e2d4f7c20f5cd4998fa387a3b8ac9c8c` |
| `acvp/ML-DSA-sigGen-FIPS204-internalProjection.json` | `ML-DSA-sigGen-FIPS204/internalProjection.json` | `ba88872cab864233a00a440bd8702fc6592ab28c46f556d608c82e36a6b0d3b6` |
| `acvp/ML-DSA-sigVer-FIPS204-internalProjection.json` | `ML-DSA-sigVer-FIPS204/internalProjection.json` | `4854f7925098fab1a5d934ad9d18c7173588257fded326749977630d5fe9173a` |

The `internalProjection` files contain both the inputs and the expected
outputs. They are the sample gen-val vectors published by NIST, not a CAVP
certificate.

## Falcon round-3 KAT

Source archive: https://falcon-sign.info/falcon-round3.zip

| Local file | Upstream path | SHA-256 |
| --- | --- | --- |
| `falcon-round3/falcon512-KAT.rsp` | `falcon-round3/KAT/falcon512-KAT.rsp` | `dd75c946fdedef4ec46a2bee7e10c65c9126f1a839b9ced6921fd45f7354b5cd` |
| `falcon-round3/falcon1024-KAT.rsp` | `falcon-round3/KAT/falcon1024-KAT.rsp` | `036a0bf5260573cec44977284dfef756cd1143db9961b981bd1fb55828acb20d` |

Each file contains 100 known-answer records.
