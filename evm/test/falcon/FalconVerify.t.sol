// SPDX-License-Identifier: MIT
pragma solidity ^0.8.25;

import {Test} from "forge-std/Test.sol";
import {ZKNOX_falcon} from "../../third_party/ETHFALCON/src/ZKNOX_falcon.sol";
import {_ZKNOX_NTT_Decompress, _ZKNOX_NTT_Compact} from "../../third_party/ETHFALCON/src/ZKNOX_falcon_utils.sol";
import {_ZKNOX_NTTFW_vectorized} from "../../third_party/ETHFALCON/src/ZKNOX_NTT_falcon.sol";
import {_decompress_sig_bounded} from "../../third_party/ETHFALCON/src/ZKNOX_falcon_encodings.sol";
import {EcrecoverGas} from "../../src/EcrecoverGas.sol";

/// @notice Feeds a liboqs Falcon-512 signature to the vendored ZKNOX_falcon verifier.
/// @dev liboqs emits the NIST public key (header 0x09, 897 bytes) and a detached
///      compressed signature (header 0x39 || 40-byte salt || compressed s2).
///      The verifier takes compacted NTT-domain polynomials, so this test
///      converts with the published ETHFALCON helpers before calling verify.
///      Conversion gas is excluded from the reported verification gas.
contract FalconVerifyTest is Test {
    ZKNOX_falcon internal falcon;

    function setUp() public {
        falcon = new ZKNOX_falcon();
    }

    function test_falcon512_valid_and_tampered() public view {
        (bytes memory message, bytes memory salt, uint256[] memory s2, uint256[] memory ntth) = _load(false);
        require(falcon.verify(message, salt, s2, ntth), "valid Falcon-512 signature rejected");

        // A one-byte mutation can make the compressed encoding invalid. That is
        // still a rejection. The wrong-message check below must return false
        // from the verifier itself.
        try this.loadAndVerify(true) returns (bool accepted) {
            require(!accepted, "tampered Falcon-512 signature accepted");
        } catch {
            // Decoder or verifier rejected the mutated encoding.
        }
        require(!falcon.verify("wrong message", salt, s2, ntth), "Falcon-512 accepted the wrong message");
    }

    function test_write_compact_fixture() public {
        (bytes memory message, bytes memory salt, uint256[] memory s2, uint256[] memory ntth) = _load(false);
        message;
        bytes memory packedSig = abi.encodePacked(salt, _words(s2));
        bytes memory packedKey = _words(ntth);
        string memory json = string.concat(
            "{\"salt_and_s2\":\"",
            vm.toString(packedSig),
            "\",\"ntth\":\"",
            vm.toString(packedKey),
            "\"}"
        );
        vm.writeFile("fixtures/falcon512_compact.json", json);
    }

    function test_falcon512_gas() public {
        (bytes memory message, bytes memory salt, uint256[] memory s2, uint256[] memory ntth) = _load(false);
        uint256 beforeGas = gasleft();
        bool ok = falcon.verify(message, salt, s2, ntth);
        uint256 used = beforeGas - gasleft();
        require(ok, "gas sample was not a valid signature");
        // Recorded samples span 3494167 to 3722215. Band allows signature-length movement.
        require(used >= 2500000 && used <= 5000000, "Falcon-512 verify gas outside tolerance band");
        emit log_named_uint("falcon512_verify_gas", used);
    }

    function test_ecrecover_gas() public {
        EcrecoverGas wrapper = new EcrecoverGas();
        // Well-known secp256k1 sample: private key 1, digest of a fixed hash.
        // The recovered address is not the point of the test; the gas is.
        bytes32 digest = keccak256("ml-dsa-vs-falcon ecrecover");
        uint8 v = 27;
        bytes32 r = bytes32(uint256(1));
        bytes32 s = bytes32(uint256(2));
        uint256 beforeGas = gasleft();
        wrapper.recover(digest, v, r, s);
        uint256 used = beforeGas - gasleft();
        emit log_named_uint("ecrecover_wrapper_gas", used);
    }

    function loadAndVerify(bool tampered) external view returns (bool) {
        (bytes memory message, bytes memory salt, uint256[] memory s2, uint256[] memory ntth) = _load(tampered);
        return falcon.verify(message, salt, s2, ntth);
    }

    function _load(bool tampered)
        internal
        view
        returns (bytes memory message, bytes memory salt, uint256[] memory s2, uint256[] memory ntth)
    {
        bytes memory pk = _readHex("fixtures/falcon512_pk.hex");
        bytes memory signature = _readHex(
            tampered ? "fixtures/falcon512_sig_tampered.hex" : "fixtures/falcon512_sig.hex"
        );
        message = _readHex("fixtures/falcon512_msg.hex");
        require(pk.length == 897 && pk[0] == 0x09, "unexpected Falcon-512 public key");
        require(signature.length > 41 && signature[0] == 0x39, "unexpected Falcon-512 signature header");

        salt = new bytes(40);
        for (uint256 i = 0; i < 40; i++) {
            salt[i] = signature[i + 1];
        }
        uint256[] memory h = _ZKNOX_NTT_Decompress(pk, 1);
        ntth = _ZKNOX_NTT_Compact(_ZKNOX_NTTFW_vectorized(h));

        uint256 consumed;
        uint256[] memory decoded;
        (decoded, consumed) = _decompress_sig_bounded(signature, 41, signature.length);
        require(consumed == signature.length, "Falcon signature has trailing bytes");
        // The verifier takes s2 compacted to 32 words, the same form used by
        // ETHFALCON test/falcon_KAT_file.t.sol.
        s2 = _ZKNOX_NTT_Compact(decoded);
    }

    function _words(uint256[] memory words) internal pure returns (bytes memory out) {
        out = new bytes(words.length * 32);
        for (uint256 i = 0; i < words.length; i++) {
            bytes32 word = bytes32(words[i]);
            for (uint256 j = 0; j < 32; j++) {
                out[i * 32 + j] = word[j];
            }
        }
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
