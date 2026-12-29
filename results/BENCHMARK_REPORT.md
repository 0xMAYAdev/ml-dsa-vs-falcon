# Benchmark report

This report is generated from the JSON dumps in `results/`.
Re-run `python generate_report.py` after a new measurement.
The numbers belong to the machine and library versions recorded in
those dumps. They are not portable constants.

## Original timing benchmark

- liboqs: 0.17.0
- Python: 3.12.3
- platform: Linux-6.12.120+-x86_64-with-glibc2.39
- message bytes: 34

| Scheme | Public key | Signature median | Keygen median ms | Sign median ms | Verify median ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| ML-DSA-44 | 1312 | 2420.0 | 0.040 | 0.104 | 0.041 |
| ML-DSA-65 | 1952 | 3309.0 | 0.064 | 0.143 | 0.063 |
| ML-DSA-87 | 2592 | 4627.0 | 0.096 | 0.191 | 0.093 |
| Falcon-512 | 897 | 655.0 | 10.752 | 0.398 | 0.099 |
| Falcon-1024 | 1793 | 1270.0 | 29.266 | 0.585 | 0.137 |

## Message-size performance

- CPU: Intel(R) Xeon(R) Processor
- logical CPUs: 4
- liboqs: 0.17.0
- Python: 3.12.3

| Scheme | Message | Sign median ms | Sign stdev ms | Verify median ms | Verify stdev ms |
| --- | --- | ---: | ---: | ---: | ---: |
| ML-DSA-44 | small (32 B) | 0.082 | 0.084 | 0.039 | 0.013 |
| ML-DSA-44 | medium (1024 B) | 0.113 | 0.104 | 0.042 | 0.002 |
| ML-DSA-44 | large (1048576 B) | 4.195 | 0.134 | 4.010 | 0.192 |
| ML-DSA-65 | small (32 B) | 0.150 | 0.120 | 0.060 | 0.006 |
| ML-DSA-65 | medium (1024 B) | 0.151 | 0.057 | 0.065 | 0.011 |
| ML-DSA-65 | large (1048576 B) | 4.348 | 0.371 | 4.093 | 0.077 |
| ML-DSA-87 | small (32 B) | 0.187 | 0.113 | 0.089 | 0.014 |
| ML-DSA-87 | medium (1024 B) | 0.178 | 0.100 | 0.094 | 0.006 |
| ML-DSA-87 | large (1048576 B) | 4.316 | 0.144 | 4.122 | 0.080 |
| Falcon-512 | small (32 B) | 0.366 | 0.012 | 0.092 | 0.006 |
| Falcon-512 | medium (1024 B) | 0.380 | 0.079 | 0.095 | 0.008 |
| Falcon-512 | large (1048576 B) | 4.494 | 0.127 | 4.048 | 0.144 |
| Falcon-1024 | small (32 B) | 0.734 | 0.041 | 0.177 | 0.024 |
| Falcon-1024 | medium (1024 B) | 0.728 | 0.048 | 0.179 | 0.007 |
| Falcon-1024 | large (1048576 B) | 4.284 | 0.874 | 3.053 | 0.434 |

## EIP-2028 calldata

| Scheme | Public key bytes | Signature bytes median | Signature gas median | Public key + signature gas median |
| --- | ---: | ---: | ---: | ---: |
| ML-DSA-44 | 1312 | 2420.0 | 38384.0 | 59328.0 |
| ML-DSA-65 | 1952 | 3309.0 | 52584.0 | 83696.0 |
| ML-DSA-87 | 2592 | 4627.0 | 73576.0 | 114916.0 |
| Falcon-512 | 897 | 654.0 | 10450.0 | 24754.0 |
| Falcon-1024 | 1793 | 1270.0 | 20310.0 | 48902.0 |

## Measured on-chain verification gas

| Scheme | Median gas | Min | Max |
| --- | ---: | ---: | ---: |
| ML-DSA-44 | 518255 | 517898 | 518700 |
| ML-DSA-65 | 670210 | 669974 | 670548 |
| ML-DSA-87 | 1043991 | 1043387 | 1044330 |
| Falcon-512 | 3494569 | 3494569 | 3725029 |
| ECDSA-ecrecover-wrapper | 3859 | 3859 | 3859 |

Falcon-1024 was not measured. The vendored ETHFALCON main-branch verifier ZKNOX_falcon is Falcon-512 only. No Falcon-1024 verifier on that commit was confirmed against liboqs output, so no gas number is reported.

## Charts

![keygen_median_ms](charts/keygen_median_ms.png)

![message_size_verify](charts/message_size_verify.png)

![onchain_verify_gas](charts/onchain_verify_gas.png)

![signature_sizes](charts/signature_sizes.png)

![verify_median_ms](charts/verify_median_ms.png)

## Reproduce

```bash
python scripts/reproduce_all.py
```
