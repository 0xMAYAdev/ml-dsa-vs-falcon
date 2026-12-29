// SPDX-License-Identifier: MIT
pragma solidity ^0.8.25;

import {Test} from "forge-std/Test.sol";
import {ZKNOX_dilithium} from "../../third_party/ETHDILITHIUM/src/ZKNOX_dilithium.sol";
import {ZKNOX_dilithium65} from "../../third_party/ETHDILITHIUM/src/ZKNOX_dilithium65.sol";
import {ZKNOX_dilithium87} from "../../third_party/ETHDILITHIUM/src/ZKNOX_dilithium87.sol";

/// @notice Runs one mapped Wycheproof empty-context vector.
/// @dev The Python driver selects the case with WYCHEPROOF_STEM, WYCHEPROOF_LEVEL,
///      and WYCHEPROOF_EXPECT_VALID so one Foundry process does not retain every
///      expanded key.
contract WycheproofMLDSATest is Test {
    function test_one_mapped_wycheproof_vector() public {
        string memory stem = vm.envString("WYCHEPROOF_STEM");
        string memory level = vm.envString("WYCHEPROOF_LEVEL");
        bool want = vm.envBool("WYCHEPROOF_EXPECT_VALID");
        address helper = _deployHelper();
        bytes memory pk = _readHex(string.concat("fixtures/wycheproof/", stem, "_pk.hex"));
        bytes memory message = _readHex(string.concat("fixtures/wycheproof/", stem, "_msg.hex"));
        bytes memory signature = _readHex(string.concat("fixtures/wycheproof/", stem, "_sig.hex"));
        bool accepted;
        if (keccak256(bytes(level)) == keccak256("44")) {
            accepted = new ZKNOX_dilithium(helper).verify(pk, message, signature, "");
        } else if (keccak256(bytes(level)) == keccak256("65")) {
            accepted = new ZKNOX_dilithium65(helper).verify(pk, message, signature, "");
        } else {
            accepted = new ZKNOX_dilithium87(helper).verify(pk, message, signature, "");
        }
        require(accepted == want, "on-chain verifier disagreed with a mapped Wycheproof vector");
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
