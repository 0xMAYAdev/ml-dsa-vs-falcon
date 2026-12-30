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
| ML-DSA-44 | 1312 | 2420.0 | 0.037 | 0.091 | 0.037 |
| ML-DSA-65 | 1952 | 3309.0 | 0.059 | 0.148 | 0.058 |
| ML-DSA-87 | 2592 | 4627.0 | 0.085 | 0.170 | 0.084 |
| Falcon-512 | 897 | 655.0 | 10.092 | 0.353 | 0.086 |
| Falcon-1024 | 1793 | 1271.0 | 36.626 | 0.694 | 0.164 |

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

## Calldata prices

EIP-2028 is the classic 4 / 16 rule. EIP-7623 is the 10 / 40 floor,
live on mainnet since Pectra. EIP-7976 is the 64 gas/byte floor,
live on Sepolia and Hoodi and scheduled for mainnet on 26 January 2027.

| Scheme | Public key bytes | Signature bytes median | Sig EIP-2028 | Sig EIP-7623 floor | Sig EIP-7976 floor | PK+sig EIP-2028 | PK+sig EIP-7623 floor | PK+sig EIP-7976 floor |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ML-DSA-44 | 1312 | 2420.0 | 38384.0 | 95960.0 | 154880.0 | 59316.0 | 148290.0 | 238848.0 |
| ML-DSA-65 | 1952 | 3309.0 | 52578.0 | 131445.0 | 211776.0 | 83762.0 | 209405.0 | 336704.0 |
| ML-DSA-87 | 2592 | 4627.0 | 73600.0 | 184000.0 | 296128.0 | 114952.0 | 287380.0 | 462016.0 |
| Falcon-512 | 897 | 654.0 | 10454.0 | 26135.0 | 41856.0 | 24746.0 | 61865.0 | 99264.0 |
| Falcon-1024 | 1793 | 1270.0 | 20304.0 | 50760.0 | 81280.0 | 48908.0 | 122270.0 | 196032.0 |

## Measured on-chain verification gas

| Scheme | Median gas | Min | Max |
| --- | ---: | ---: | ---: |
| ML-DSA-44 | 518373 | 518289 | 518799 |
| ML-DSA-65 | 670381 | 670103 | 670579 |
| ML-DSA-87 | 1043946 | 1043596 | 1044402 |
| Falcon-512 | 3719803 | 3494167 | 3722215 |
| Falcon-512-falcon8 | 336175 | 312569 | 336955 |
| Falcon-1024 | 646597 | 622471 | 646597 |
| ECDSA-ecrecover-wrapper | 3859 | 3859 | 3859 |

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
