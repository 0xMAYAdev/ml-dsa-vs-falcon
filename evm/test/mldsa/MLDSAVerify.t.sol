// SPDX-License-Identifier: MIT
pragma solidity ^0.8.25;

import {Test} from "forge-std/Test.sol";
import {ZKNOX_dilithium} from "../../third_party/ETHDILITHIUM/src/ZKNOX_dilithium.sol";
import {ZKNOX_dilithium65} from "../../third_party/ETHDILITHIUM/src/ZKNOX_dilithium65.sol";
import {ZKNOX_dilithium87} from "../../third_party/ETHDILITHIUM/src/ZKNOX_dilithium87.sol";

/// @notice Feeds liboqs ML-DSA signatures to the vendored ZKNox verifiers.
/// @dev Public keys are expanded off-chain by the published ETHDILITHIUM JS
///      helpers. Signatures and messages are the raw liboqs / FIPS 204 bytes.
///      Context is empty, matching liboqs Signature.sign default.
contract MLDSAVerifyTest is Test {
    ZKNOX_dilithium internal verifier44;
    ZKNOX_dilithium65 internal verifier65;
    ZKNOX_dilithium87 internal verifier87;

    function setUp() public {
        address helper = _deployHelper();
        verifier44 = new ZKNOX_dilithium(helper);
        verifier65 = new ZKNOX_dilithium65(helper);
        verifier87 = new ZKNOX_dilithium87(helper);
    }

    function test_mldsa44_valid_and_tampered() public view {
        _checkMldsa44(true);
    }

    function test_mldsa65_valid_and_tampered() public view {
        _checkMldsa65(true);
    }

    function test_mldsa87_valid_and_tampered() public view {
        _checkMldsa87(true);
    }

    function test_mldsa44_gas() public {
        uint256 gasUsed = _gasMldsa44();
        emit log_named_uint("mldsa44_verify_gas", gasUsed);
    }

    function test_mldsa65_gas() public {
        uint256 gasUsed = _gasMldsa65();
        emit log_named_uint("mldsa65_verify_gas", gasUsed);
    }

    function test_mldsa87_gas() public {
        uint256 gasUsed = _gasMldsa87();
        emit log_named_uint("mldsa87_verify_gas", gasUsed);
    }

    function _checkMldsa44(bool) internal view {
        bytes memory pk = _readHex("fixtures/mldsa44_pk_expanded.hex");
        bytes memory message = _readHex("fixtures/mldsa44_msg.hex");
        bytes memory signature = _readHex("fixtures/mldsa44_sig.hex");
        bytes memory tampered = _readHex("fixtures/mldsa44_sig_tampered.hex");
        require(verifier44.verify(pk, message, signature, ""), "valid ML-DSA-44 signature rejected");
        require(!verifier44.verify(pk, message, tampered, ""), "tampered ML-DSA-44 signature accepted");
        require(!verifier44.verify(pk, "wrong message", signature, ""), "ML-DSA-44 accepted the wrong message");
    }

    function _checkMldsa65(bool) internal view {
        bytes memory pk = _readHex("fixtures/mldsa65_pk_expanded.hex");
        bytes memory message = _readHex("fixtures/mldsa65_msg.hex");
        bytes memory signature = _readHex("fixtures/mldsa65_sig.hex");
        bytes memory tampered = _readHex("fixtures/mldsa65_sig_tampered.hex");
        require(verifier65.verify(pk, message, signature, ""), "valid ML-DSA-65 signature rejected");
        require(!verifier65.verify(pk, message, tampered, ""), "tampered ML-DSA-65 signature accepted");
        require(!verifier65.verify(pk, "wrong message", signature, ""), "ML-DSA-65 accepted the wrong message");
    }

    function _checkMldsa87(bool) internal view {
        bytes memory pk = _readHex("fixtures/mldsa87_pk_expanded.hex");
        bytes memory message = _readHex("fixtures/mldsa87_msg.hex");
        bytes memory signature = _readHex("fixtures/mldsa87_sig.hex");
        bytes memory tampered = _readHex("fixtures/mldsa87_sig_tampered.hex");
        require(verifier87.verify(pk, message, signature, ""), "valid ML-DSA-87 signature rejected");
        require(!verifier87.verify(pk, message, tampered, ""), "tampered ML-DSA-87 signature accepted");
        require(!verifier87.verify(pk, "wrong message", signature, ""), "ML-DSA-87 accepted the wrong message");
    }

    function _gasMldsa44() internal view returns (uint256) {
        bytes memory pk = _readHex("fixtures/mldsa44_pk_expanded.hex");
        bytes memory message = _readHex("fixtures/mldsa44_msg.hex");
        bytes memory signature = _readHex("fixtures/mldsa44_sig.hex");
        uint256 beforeGas = gasleft();
        bool ok = verifier44.verify(pk, message, signature, "");
        uint256 used = beforeGas - gasleft();
        require(ok, "gas sample was not a valid signature");
        // Recorded median 518373. Band allows fixture-to-fixture movement.
        require(used >= 400000 && used <= 700000, "ML-DSA-44 verify gas outside tolerance band");
        return used;
    }

    function _gasMldsa65() internal view returns (uint256) {
        bytes memory pk = _readHex("fixtures/mldsa65_pk_expanded.hex");
        bytes memory message = _readHex("fixtures/mldsa65_msg.hex");
        bytes memory signature = _readHex("fixtures/mldsa65_sig.hex");
        uint256 beforeGas = gasleft();
        bool ok = verifier65.verify(pk, message, signature, "");
        uint256 used = beforeGas - gasleft();
        require(ok, "gas sample was not a valid signature");
        // Recorded median 670381. Band allows fixture-to-fixture movement.
        require(used >= 500000 && used <= 900000, "ML-DSA-65 verify gas outside tolerance band");
        return used;
    }

    function _gasMldsa87() internal view returns (uint256) {
        bytes memory pk = _readHex("fixtures/mldsa87_pk_expanded.hex");
        bytes memory message = _readHex("fixtures/mldsa87_msg.hex");
        bytes memory signature = _readHex("fixtures/mldsa87_sig.hex");
        uint256 beforeGas = gasleft();
        bool ok = verifier87.verify(pk, message, signature, "");
        uint256 used = beforeGas - gasleft();
        require(ok, "gas sample was not a valid signature");
        // Recorded median 1043946. Band allows fixture-to-fixture movement.
        require(used >= 800000 && used <= 1400000, "ML-DSA-87 verify gas outside tolerance band");
        return used;
    }

    function _deployHelper() internal returns (address helper) {
        bytes memory runtime = _readHex("third_party/ETHDILITHIUM/test/f1600_170.hex");
        bytes memory initCode = abi.encodePacked(hex"61", uint16(runtime.length), hex"8061000b5f395ff3", runtime);
        assembly {
            helper := create(0, add(initCode, 32), mload(initCode))
        }
        require(helper != address(0), "Keccak helper CREATE failed");
        require(
            helper.codehash == 0xc81c32521076a8d972e911488f29316721043e88b33e02914caae8432b89c20b,
            "Keccak helper code hash mismatch"
        );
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
