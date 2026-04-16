from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .bootloader_config_service import BootloaderConfigService
from .service import HardwareDiscoveryService
from .utils import to_yaml


def _format_output(payload: dict[str, Any], fmt: str) -> str:
    if fmt == "yaml":
        return to_yaml(payload)
    return json.dumps(payload, indent=2, sort_keys=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="hwdiscover-bootconfig", description="Generate hardware-aware bootloader configuration")
    parser.add_argument("--db", default="hwdiscover.sqlite3", help="Path to the SQLite database")
    parser.add_argument("--input", help="Path to a hardware scan JSON snapshot")
    parser.add_argument("--grub-output", help="Write generated grub.cfg text to this path")
    parser.add_argument("--systemd-boot-dir", help="Write systemd-boot entry files into this directory")
    parser.add_argument("--format", choices=("text", "json", "yaml"), default="text")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.input:
        payload = BootloaderConfigService.from_json_file(args.input).generate()
    else:
        service = HardwareDiscoveryService(args.db)
        payload = service.generate_bootloader_config()

    if args.grub_output:
        Path(args.grub_output).write_text(payload["grub_cfg"], encoding="utf-8")
    if args.systemd_boot_dir:
        output_dir = Path(args.systemd_boot_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        for file_name, content in payload.get("systemd_boot_entries", {}).items():
            (output_dir / file_name).write_text(content, encoding="utf-8")

    if args.format == "text":
        print(payload["grub_cfg"], end="")
    else:
        print(_format_output(payload, args.format))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
