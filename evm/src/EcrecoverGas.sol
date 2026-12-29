// SPDX-License-Identifier: MIT
pragma solidity ^0.8.25;

/// @notice Thin wrapper so a Foundry test can measure the gas of ecrecover.
/// @dev The precompile itself is specified at 3,000 gas. This wrapper's
///      measured cost includes the Solidity call around that precompile.
contract EcrecoverGas {
    function recover(bytes32 digest, uint8 v, bytes32 r, bytes32 s) external pure returns (address) {
        return ecrecover(digest, v, r, s);
    }
}
