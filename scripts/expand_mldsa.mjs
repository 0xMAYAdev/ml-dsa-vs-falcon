#!/usr/bin/env node
// Expand a FIPS 204 ML-DSA public key into the flat blob expected by the
// vendored ZKNox ETHDILITHIUM verifiers. The expansion itself is the published
// helper from that repository; this script only reads and writes bytes.
//
// Usage:
//   node scripts/expand_mldsa.mjs 44 <pk-hex-file> <blob-hex-out>

import { readFileSync, writeFileSync } from "node:fs";
import { decodePublicKey, recoverAhat, compact_poly_256 } from "../third_party/ETHDILITHIUM/js/utils_mldsa.js";
import { ntt, polyShiftD } from "../third_party/ETHDILITHIUM/js/ntt_mldsa.js";
import { publicKeyToBlob65 } from "../third_party/ETHDILITHIUM/js/mldsa65.js";
import { publicKeyToBlob87 } from "../third_party/ETHDILITHIUM/js/mldsa87.js";

const level = process.argv[2];
const pkPath = process.argv[3];
const outPath = process.argv[4];
if (!level || !pkPath || !outPath) {
  console.error("usage: node scripts/expand_mldsa.mjs <44|65|87> <pk-hex> <blob-hex-out>");
  process.exit(2);
}

const pk = Uint8Array.from(Buffer.from(readFileSync(pkPath, "utf8").trim().replace(/^0x/, ""), "hex"));
const word = (x) => BigInt(x).toString(16).padStart(64, "0");

function expand44(publicKey) {
  // Same layout as ZKNoxHQ/ETHDILITHIUM js/gen_test_vectors44.js expand44:
  // 20 polynomials, each a length word of 32 followed by 32 words, then a
  // length word of 64 and tr = SHAKE256(pk, 64). 21,216 bytes.
  const { rho, t1, tr } = decodePublicKey(publicKey);
  const aHat = recoverAhat(rho, 4, 4);
  const t1Hat = t1.map((p) => ntt(polyShiftD(p)));
  const polys = [...aHat.flat(), ...t1Hat];
  const body = polys.map((p) => word(32) + compact_poly_256(p, 32).map(word).join("")).join("");
  const blob = body + word(64) + Buffer.from(tr).toString("hex");
  if (blob.length !== 21216 * 2) {
    throw new Error(`ML-DSA-44 blob is ${blob.length / 2} bytes, expected 21216`);
  }
  return blob;
}

let blobHex;
if (level === "44") {
  if (pk.length !== 1312) throw new Error(`ML-DSA-44 public key must be 1312 bytes, got ${pk.length}`);
  blobHex = expand44(pk);
} else if (level === "65") {
  blobHex = publicKeyToBlob65(pk).replace(/^0x/, "");
} else if (level === "87") {
  blobHex = publicKeyToBlob87(pk).replace(/^0x/, "");
} else {
  throw new Error(`unsupported ML-DSA level ${level}`);
}

writeFileSync(outPath, blobHex + "\n");
