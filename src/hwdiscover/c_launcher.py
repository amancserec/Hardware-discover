from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


def _resolve_executable() -> str:
    direct = shutil.which("hwdiscover-c")
    if direct:
        return direct

    repo_guess = Path(__file__).resolve().parents[2] / "c-core" / "build" / "hwdiscover-c.exe"
    if repo_guess.exists():
        return str(repo_guess)

    raise FileNotFoundError("hwdiscover-c executable not found. Install C aliases with CMake install or add hwdiscover-c to PATH.")


def main() -> int:
    try:
        executable = _resolve_executable()
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    result = subprocess.run([executable, *sys.argv[1:]], check=False)
    return int(result.returncode)


if __name__ == "__main__":
    raise SystemExit(main())

