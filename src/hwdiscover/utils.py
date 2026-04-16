from __future__ import annotations

import json
import math
import os
import platform
import shlex
import shutil
import subprocess
from pathlib import Path
from typing import Any


def read_text(path: str | Path, default: str = "") -> str:
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return default


def read_lines(path: str | Path) -> list[str]:
    data = read_text(path)
    return [line for line in data.splitlines() if line.strip()]


def command_exists(command: str) -> bool:
    return shutil.which(command) is not None


def run_command(command: str, *args: str, timeout: float = 10.0) -> str:
    if not command_exists(command):
        return ""
    try:
        completed = subprocess.run(
            [command, *args],
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    output = completed.stdout.strip()
    if output:
        return output
    return completed.stderr.strip()


def system_summary() -> dict[str, Any]:
    return {
        "hostname": platform.node(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "kernel": platform.release(),
        "python": platform.python_version(),
    }


def sha256_json(data: Any) -> str:
    import hashlib

    canonical = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def human_mb(value_bytes: int | float) -> float:
    return round(float(value_bytes) / (1024 * 1024), 2)


def parse_frequency_mhz(value: str) -> float | None:
    text = value.strip().lower().replace("mhz", "").replace("ghz", "")
    try:
        value_float = float(text)
    except ValueError:
        return None
    if "ghz" in value.lower():
        value_float *= 1000.0
    return round(value_float, 2)


def scalar_to_yaml(value: Any) -> str:
    if value is True:
        return "true"
    if value is False:
        return "false"
    if value is None:
        return "null"
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
            return "null"
        return str(value)
    text = str(value)
    if not text:
        return '""'
    if any(ch in text for ch in [":", "#", "{", "}", "[", "]", ",", "\n", "\r", "\t", '"']):
        return json.dumps(text)
    return text


def to_yaml(value: Any, indent: int = 0) -> str:
    prefix = "  " * indent
    if isinstance(value, dict):
        lines: list[str] = []
        for key, item in value.items():
            if isinstance(item, (dict, list)) and item:
                lines.append(f"{prefix}{key}:")
                lines.append(to_yaml(item, indent + 1))
            elif isinstance(item, list) and not item:
                lines.append(f"{prefix}{key}: []")
            else:
                lines.append(f"{prefix}{key}: {scalar_to_yaml(item)}")
        return "\n".join(lines)
    if isinstance(value, list):
        lines = []
        for item in value:
            if isinstance(item, (dict, list)) and item:
                lines.append(f"{prefix}-")
                lines.append(to_yaml(item, indent + 1))
            elif isinstance(item, list) and not item:
                lines.append(f"{prefix}- []")
            else:
                lines.append(f"{prefix}- {scalar_to_yaml(item)}")
        return "\n".join(lines)
    return f"{prefix}{scalar_to_yaml(value)}"
