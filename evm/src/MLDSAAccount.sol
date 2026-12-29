// SPDX-License-Identifier: MIT
pragma solidity ^0.8.25;

import {ZKNOX_dilithium} from "../third_party/ETHDILITHIUM/src/ZKNOX_dilithium.sol";

/// @notice Minimal ERC-4337-style account that authorizes a user operation
///         with an ML-DSA-44 signature.
/// @dev Experimental. Not a full EntryPoint integration. `validateUserOp`
///      checks the ML-DSA signature over `userOpHash` and returns 0 on
///      success or 1 on failure, matching the ERC-4337 validation convention.
contract MLDSAAccount {
    ZKNOX_dilithium public immutable verifier;
    bytes public expandedKey;

    error BadSignature();

    constructor(ZKNOX_dilithium verifier_, bytes memory expandedKey_) {
        verifier = verifier_;
        expandedKey = expandedKey_;
    }

    function validateUserOp(bytes32 userOpHash, bytes calldata signature) external view returns (uint256) {
        bool ok = verifier.verify(expandedKey, abi.encodePacked(userOpHash), signature, "");
        return ok ? 0 : 1;
    }
}
