#!/usr/bin/env python3
"""Run C2SP Wycheproof ML-DSA verify vectors against liboqs.

Vectors are the pinned copies in third_party/wycheproof/, taken from
C2SP/wycheproof commit 20b256949ea8f21a11375619b1825027ca0668bd.

A disagreement is a case where liboqs accepts a vector marked invalid, or
rejects a vector marked valid. Wrong-length public keys raise ValueError in
this liboqs-python build; that is counted as a rejection.

Wycheproof has no Falcon verify vectors. This script does not invent any.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import oqs

ROOT = Path(__file__).resolve().parents[1]
VECTOR_DIR = ROOT / "third_party" / "wycheproof"
SCHEMES = {
    "ML-DSA-44": VECTOR_DIR / "mldsa_44_verify_test.json",
    "ML-DSA-65": VECTOR_DIR / "mldsa_65_verify_test.json",
    "ML-DSA-87": VECTOR_DIR / "mldsa_87_verify_test.json",
}


def _verify(verifier: oqs.Signature, message: bytes, signature: bytes, context: bytes, public_key: bytes) -> bool:
    try:
        if context:
            return bool(verifier.verify_with_ctx_str(message, signature, context, public_key))
        return bool(verifier.verify(message, signature, public_key))
    except (ValueError, RuntimeError):
        return False


def run_scheme(scheme: str, path: Path) -> dict[str, object]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    passed = 0
    failed = 0
    skipped = 0
    disagreements: list[dict[str, object]] = []
    with oqs.Signature(scheme) as verifier:
        for group in payload["testGroups"]:
            public_key = bytes.fromhex(group["publicKey"])
            for test in group["tests"]:
                context = bytes.fromhex(test.get("ctx", ""))
                message = bytes.fromhex(test["msg"])
                signature = bytes.fromhex(test["sig"])
                expected = test["result"] == "valid"
                if len(context) > 255:
                    accepted = False
                else:
                    accepted = _verify(verifier, message, signature, context, public_key)
                if accepted == expected:
                    passed += 1
                else:
                    failed += 1
                    disagreements.append(
                        {
                            "tcId": test["tcId"],
                            "comment": test.get("comment", ""),
                            "flags": test.get("flags", []),
                            "expected": test["result"],
                            "liboqs_accepted": accepted,
                        }
                    )
    return {
        "scheme": scheme,
        "source": str(path.relative_to(ROOT)),
        "tests": passed + failed + skipped,
        "passed": passed,
        "failed": failed,
        "disagreements": disagreements,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json-out", type=Path, default=ROOT / "results" / "wycheproof_mldsa.json")
    args = parser.parse_args()
    results = [run_scheme(scheme, path) for scheme, path in SCHEMES.items()]
    summary = {
        "meta": {
            "source": "C2SP/wycheproof",
            "commit": "20b256949ea8f21a11375619b1825027ca0668bd",
            "files": [path.name for path in SCHEMES.values()],
            "falcon_vectors": "Wycheproof has no Falcon verify vectors",
            "liboqs": oqs.oqs_version(),
            "liboqs_python": oqs.oqs_python_version(),
        },
        "results": results,
    }
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    total_failed = 0
    for row in results:
        print(f"{row['scheme']}: {row['passed']}/{row['tests']} matched, {row['failed']} disagreements")
        total_failed += int(row["failed"])
        for item in row["disagreements"][:12]:
            print(
                f"  tcId {item['tcId']}: expected {item['expected']}, liboqs accepted={item['liboqs_accepted']} ({item['comment']})"
            )
    print(f"wrote {args.json_out}")
    return 1 if total_failed else 0


if __name__ == "__main__":
    sys.exit(main())
