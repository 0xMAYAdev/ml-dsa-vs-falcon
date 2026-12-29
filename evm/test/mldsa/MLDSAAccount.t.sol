// SPDX-License-Identifier: MIT
pragma solidity ^0.8.25;

import {Test} from "forge-std/Test.sol";
import {ZKNOX_dilithium} from "../../third_party/ETHDILITHIUM/src/ZKNOX_dilithium.sol";
import {MLDSAAccount} from "../../src/MLDSAAccount.sol";

/// @notice Checks the experimental ML-DSA account against a real liboqs signature
///         over a 32-byte userOpHash.
contract MLDSAAccountTest is Test {
    function test_validate_user_op_accepts_and_rejects() public {
        address helper = _deployHelper();
        ZKNOX_dilithium verifier = new ZKNOX_dilithium(helper);
        bytes memory pk = _readHex("fixtures/mldsa44_account_pk_expanded.hex");
        bytes memory hashBytes = _readHex("fixtures/mldsa44_userophash.hex");
        bytes memory signature = _readHex("fixtures/mldsa44_account_sig.hex");
        bytes memory tampered = _readHex("fixtures/mldsa44_account_sig_tampered.hex");
        require(hashBytes.length == 32, "userOpHash fixture must be 32 bytes");
        bytes32 userOpHash;
        assembly {
            userOpHash := mload(add(hashBytes, 32))
        }

        MLDSAAccount account = new MLDSAAccount(verifier, pk);
        require(account.validateUserOp(userOpHash, signature) == 0, "valid userOp signature rejected");
        require(account.validateUserOp(userOpHash, tampered) == 1, "tampered userOp signature accepted");
        require(account.validateUserOp(bytes32(uint256(userOpHash) ^ 1), signature) == 1, "wrong userOpHash accepted");

        uint256 beforeGas = gasleft();
        uint256 result = account.validateUserOp(userOpHash, signature);
        uint256 used = beforeGas - gasleft();
        require(result == 0, "gas sample was not a valid signature");
        emit log_named_uint("mldsa_account_validate_gas", used);
    }

    function _deployHelper() internal returns (address helper) {
        bytes memory runtime = _readHex("third_party/ETHDILITHIUM/test/f1600_170.hex");
        bytes memory initCode = abi.encodePacked(hex"61", uint16(runtime.length), hex"8061000b5f395ff3", runtime);
        assembly {
            helper := create(0, add(initCode, 32), mload(initCode))
        }
        require(helper != address(0), "Keccak helper CREATE failed");
    }

    function _readHex(string memory path) internal view returns (bytes memory) {
        string memory raw = vm.readFile(path);
        return vm.parseBytes(string.concat("0x", _trim(raw)));
    }

    function _trim(string memory value) internal pure returns (string memory) {
        bytes memory b = bytes(value);
        uint256 end = b.length;
        while (end > 0 && (b[end - 1] == 0x0a || b[end - 1] == 0x0d || b[end - 1] == 0x20)) {
            end--;
        }
        bytes memory out = new bytes(end);
        for (uint256 i = 0; i < end; i++) {
            out[i] = b[i];
        }
        return string(out);
    }
}
