"""Exact EIP-2028 calldata gas for raw byte strings.

Post-Istanbul, a zero calldata byte costs 4 gas and a non-zero byte costs
16 gas. This module prices the bytes it is given. It does not add the
21,000 gas transaction base cost, ABI encoding overhead, or the EIP-7623
calldata floor.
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


def describe_bytes(data: bytes) -> dict[str, int]:
    zeros = count_zero_bytes(data)
    nonzeros = len(data) - zeros
    return {
        "length_bytes": len(data),
        "zero_bytes": zeros,
        "nonzero_bytes": nonzeros,
        "eip2028_calldata_gas": calldata_gas(data),
    }
