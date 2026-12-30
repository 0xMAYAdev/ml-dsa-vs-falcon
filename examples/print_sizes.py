#!/usr/bin/env python3
"""Print liboqs key and signature lengths for the five comparison schemes."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pqsig.schemes import SCHEMES, get_scheme_info, require_mechanisms


def main() -> None:
    require_mechanisms()
    for name in SCHEMES:
        info = get_scheme_info(name)
        print(f"{name}: pk={info.public_key_bytes} sk={info.secret_key_bytes} max_sig={info.max_signature_bytes}")


if __name__ == "__main__":
    main()
