"""Calldata prices for raw byte strings.

EIP-2028 charges 4 gas per zero byte and 16 gas per non-zero byte.
EIP-7623 adds a 10 / 40 floor. EIP-7976 raises that floor to 64 gas per
byte. This module prices the bytes it is given. It does not add the
21,000 gas transaction base cost or ABI encoding overhead.
"""

from __future__ import annotations

# https://eips.ethereum.org/EIPS/eip-2028
CALLDATA_ZERO_BYTE_GAS = 4
CALLDATA_NONZERO_BYTE_GAS = 16


def count_zero_bytes(data: bytes) -> int:
    return data.count(0)


def count_nonzero_bytes(data: bytes) -> int:
    return len(data) - data.count(0)


def calldata_gas(data: bytes) -> int:
    """Return the EIP-2028 calldata gas for ``data``."""
    zeros = count_zero_bytes(data)
    nonzeros = len(data) - zeros
    return zeros * CALLDATA_ZERO_BYTE_GAS + nonzeros * CALLDATA_NONZERO_BYTE_GAS


def eip7623_floor_gas(data: bytes) -> int:
    """EIP-7623 calldata floor: 10 gas per zero byte and 40 per non-zero byte.

    tokens = zeros + 4 * nonzeros, floor = 10 * tokens.
    This floor applies when execution gas is below the floor. It is live on
    Ethereum mainnet since Pectra (7 May 2025).
    """
    zeros = count_zero_bytes(data)
    nonzeros = len(data) - zeros
    tokens = zeros + 4 * nonzeros
    return 10 * tokens


def eip7976_floor_gas(data: bytes) -> int:
    """EIP-7976 calldata floor: 64 gas per byte, zero or non-zero.

    Scheduled for Ethereum mainnet with Glamsterdam. As of 29 December 2026
    it was live on Sepolia and Hoodi and not yet on mainnet.
    """
    return 64 * len(data)


def describe_bytes(data: bytes) -> dict[str, int]:
    zeros = count_zero_bytes(data)
    nonzeros = len(data) - zeros
    return {
        "length_bytes": len(data),
        "zero_bytes": zeros,
        "nonzero_bytes": nonzeros,
        "eip2028_calldata_gas": calldata_gas(data),
        "eip7623_floor_gas": eip7623_floor_gas(data),
        "eip7976_floor_gas": eip7976_floor_gas(data),
    }
