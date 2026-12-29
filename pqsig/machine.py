"""Collect machine and library metadata for benchmark reports."""

from __future__ import annotations

import os
import platform
import sys
from pathlib import Path

import oqs


def _cpu_model() -> str:
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        for line in cpuinfo.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.lower().startswith("model name") or line.lower().startswith("cpu model"):
                return line.split(":", 1)[1].strip()
    processor = platform.processor()
    return processor or "unknown"


def _mem_total_bytes() -> int | None:
    meminfo = Path("/proc/meminfo")
    if not meminfo.exists():
        return None
    for line in meminfo.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("MemTotal:"):
            parts = line.split()
            if len(parts) >= 2:
                return int(parts[1]) * 1024
    return None


def collect_machine_metadata() -> dict[str, object]:
    """Return host, runtime, and liboqs versions for a measurement run."""
    return {
        "cpu_model": _cpu_model(),
        "cpu_count_logical": os.cpu_count(),
        "memory_total_bytes": _mem_total_bytes(),
        "os": platform.system(),
        "os_release": platform.release(),
        "machine": platform.machine(),
        "platform": platform.platform(),
        "python": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "executable": sys.executable,
        "liboqs_python": oqs.oqs_python_version(),
        "liboqs": oqs.oqs_version(),
    }
