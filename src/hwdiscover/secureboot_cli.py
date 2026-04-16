from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .secure_boot_service import SecureBootService
from .service import HardwareDiscoveryService
from .utils import to_yaml


def _format_output(payload: dict[str, Any], fmt: str) -> str:
    if fmt == "yaml":
        return to_yaml(payload)
    return json.dumps(payload, indent=2, sort_keys=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="hwdiscover-secureboot", description="Generate hardware-enhanced secure boot policy")
    parser.add_argument("--db", default="hwdiscover.sqlite3", help="Path to the SQLite database")
    parser.add_argument("--input", help="Path to a hardware scan JSON snapshot")
    parser.add_argument("--output", help="Write a human-readable report to this path")
    parser.add_argument("--format", choices=("text", "json", "yaml"), default="text")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.input:
        service = SecureBootService.from_json_file(args.input)
        payload = service.generate()
    else:
        discovery = HardwareDiscoveryService(args.db)
        payload = discovery.generate_secure_boot_policy()
    if args.output:
        Path(args.output).write_text(payload["text"], encoding="utf-8")
    if args.format == "text":
        print(payload["text"], end="")
    else:
        print(_format_output(payload, args.format))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
