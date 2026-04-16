from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .kernel_config_service import KernelConfigService
from .utils import to_yaml


def _format_output(payload: dict[str, Any], fmt: str) -> str:
    if fmt == "yaml":
        return to_yaml(payload)
    return json.dumps(payload, indent=2, sort_keys=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="hwdiscover-config", description="Generate an optimized Linux kernel configuration")
    parser.add_argument("--input", help="Path to a hardware scan JSON snapshot")
    parser.add_argument("--output", help="Write the generated .config to this path")
    parser.add_argument("--format", choices=("text", "json", "yaml"), default="text")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.input:
        service = KernelConfigService.from_json_file(args.input)
    else:
        from .service import HardwareDiscoveryService

        snapshot = HardwareDiscoveryService().discover()
        service = KernelConfigService(snapshot)
    payload = service.generate()
    if args.output:
        Path(args.output).write_text(payload["text"], encoding="utf-8")
    if args.format == "text":
        print(payload["text"], end="")
    else:
        print(_format_output(payload, args.format))
    return 0
