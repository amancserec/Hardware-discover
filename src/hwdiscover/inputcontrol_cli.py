from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .input_control_service import InputControlService
from .service import HardwareDiscoveryService
from .utils import to_yaml


def _format_output(payload: dict[str, Any], fmt: str) -> str:
    if fmt == "yaml":
        return to_yaml(payload)
    return json.dumps(payload, indent=2, sort_keys=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="hwdiscover-inputcontrol", description="Generate adaptive input device control policy")
    parser.add_argument("--db", default="hwdiscover.sqlite3", help="Path to the SQLite database")
    parser.add_argument("--input", help="Path to a hardware scan JSON snapshot")
    parser.add_argument("--output", help="Write the report to this path")
    parser.add_argument("--format", choices=("text", "json", "yaml"), default="text")
    parser.add_argument("--mode", default="focus", help="Policy mode such as focus, gaming, creative, or accessibility")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.input:
        service = InputControlService.from_json_file(args.input)
        payload = service.generate(mode=args.mode)
    else:
        discovery = HardwareDiscoveryService(args.db)
        payload = discovery.generate_input_control_policy(mode=args.mode)
    if args.output:
        Path(args.output).write_text(payload["policy"]["text"], encoding="utf-8")
    if args.format == "text":
        print(payload["policy"]["text"], end="")
    else:
        print(_format_output(payload, args.format))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
