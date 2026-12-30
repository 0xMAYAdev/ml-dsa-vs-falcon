// SPDX-License-Identifier: MIT
pragma solidity ^0.8.25;

import {Test} from "forge-std/Test.sol";
import {ZKNOX_falcon8} from "../../third_party/ETHFALCON-exp/src/ZKNOX_falcon8.sol";
import {ZKNOX_falcon1024} from "../../third_party/ETHFALCON-exp/src/ZKNOX_falcon1024.sol";

/// @notice Feeds liboqs Falcon signatures to the experimental eight-lane verifiers.
/// @dev The public key is converted off-chain into the subring form those
///      verifiers require, using the published ETHFALCON helpers. Conversion
///      gas is excluded from the reported verification gas.
contract Falcon8VerifyTest is Test {
    ZKNOX_falcon8 internal falcon8;
    ZKNOX_falcon1024 internal falcon1024;

    function setUp() public {
        address helper = _deployHelper();
        falcon8 = new ZKNOX_falcon8(helper);
        falcon1024 = new ZKNOX_falcon1024(helper);
    }

    function test_falcon8_valid_and_tampered() public view {
        (bytes memory message, bytes memory salt, uint256[] memory s2, uint256[] memory ntth) =
            _load("falcon512", false);
        require(falcon8.verify(message, salt, s2, ntth), "valid Falcon-512 signature rejected by falcon8");
        (bytes memory messageT, bytes memory saltT, uint256[] memory s2T, uint256[] memory ntthT) =
            _load("falcon512", true);
        messageT;
        saltT;
        ntthT;
        try this.verify8(message, saltT, s2T, ntth) returns (bool accepted) {
            require(!accepted, "tampered Falcon-512 signature accepted by falcon8");
        } catch {
            // A mutated encoding that no longer decompresses is also a rejection.
        }
        require(!falcon8.verify("wrong message", salt, s2, ntth), "falcon8 accepted the wrong message");
    }

    function test_falcon1024_valid_and_tampered() public view {
        (bytes memory message, bytes memory salt, uint256[] memory s2, uint256[] memory ntth) =
            _load("falcon1024", false);
        require(falcon1024.verify(message, salt, s2, ntth), "valid Falcon-1024 signature rejected");
        try this.verify1024(message, salt, s2, ntth) returns (bool) {} catch {}
        (bytes memory messageT, bytes memory saltT, uint256[] memory s2T, uint256[] memory ntthT) =
            _load("falcon1024", true);
        messageT;
        saltT;
        ntthT;
        try this.verify1024(message, saltT, s2T, ntth) returns (bool accepted) {
            require(!accepted, "tampered Falcon-1024 signature accepted");
        } catch {}
        require(!falcon1024.verify("wrong message", salt, s2, ntth), "Falcon-1024 accepted the wrong message");
    }

    function test_falcon8_gas() public {
        (bytes memory message, bytes memory salt, uint256[] memory s2, uint256[] memory ntth) =
            _load("falcon512", false);
        uint256 beforeGas = gasleft();
        bool ok = falcon8.verify(message, salt, s2, ntth);
        uint256 used = beforeGas - gasleft();
        require(ok, "gas sample was not a valid signature");
        // Recorded median 336175. Band allows signature-length movement.
        require(used >= 200000 && used <= 500000, "falcon8 verify gas outside tolerance band");
        emit log_named_uint("falcon8_verify_gas", used);
    }

    function test_falcon1024_gas() public {
        (bytes memory message, bytes memory salt, uint256[] memory s2, uint256[] memory ntth) =
            _load("falcon1024", false);
        uint256 beforeGas = gasleft();
        bool ok = falcon1024.verify(message, salt, s2, ntth);
        uint256 used = beforeGas - gasleft();
        require(ok, "gas sample was not a valid signature");
        // Recorded median 646597. Band allows signature-length movement.
        require(used >= 400000 && used <= 900000, "Falcon-1024 verify gas outside tolerance band");
        emit log_named_uint("falcon1024_verify_gas", used);
    }

    function verify8(bytes calldata message, bytes calldata salt, uint256[] calldata s2, uint256[] calldata ntth)
        external
        view
        returns (bool)
    {
        return falcon8.verify(message, salt, s2, ntth);
    }

    function verify1024(bytes calldata message, bytes calldata salt, uint256[] calldata s2, uint256[] calldata ntth)
        external
        view
        returns (bool)
    {
        return falcon1024.verify(message, salt, s2, ntth);
    }

    function _load(string memory prefix, bool tampered)
        internal
        view
        returns (bytes memory message, bytes memory salt, uint256[] memory s2, uint256[] memory ntth)
    {
        message = _readHex(string.concat("fixtures/", prefix, "_msg.hex"));
        string memory path = tampered
            ? string.concat("fixtures/", prefix, "_sig_tampered_subring.json")
            : string.concat("fixtures/", prefix, "_sig_subring.json");
        string memory json = vm.readFile(path);
        if (vm.keyExists(json, ".decode_failed")) {
            revert("tampered Falcon signature did not decode");
        }
        salt = vm.parseJsonBytes(json, ".salt");
        s2 = vm.parseJsonUintArray(json, ".s2");
        ntth = vm.parseJsonUintArray(json, ".ntth");
    }

    function _deployHelper() internal returns (address helper) {
        bytes memory runtime = _readHex("third_party/ETHFALCON-exp/test/f1600_zknox.hex");
        bytes memory initCode = abi.encodePacked(hex"61", uint16(runtime.length), hex"8061000b5f395ff3", runtime);
        assembly {
            helper := create(0, add(initCode, 32), mload(initCode))
        }
        require(helper != address(0), "Keccak helper CREATE failed");
        require(
            helper.codehash == 0x00f497d8e04ceac8ae4430fb0b09a92b890b5bd49526c3d11510987d9c7beeab,
            "diagonal Keccak helper code hash mismatch"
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
