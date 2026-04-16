from __future__ import annotations

import argparse
import json
from pathlib import Path

from .service import HardwareDiscoveryService
from .unified_security_service import UnifiedSecurityService
from .utils import to_yaml


def _format_output(payload: dict, fmt: str) -> str:
    if fmt == "yaml":
        return to_yaml(payload)
    return json.dumps(payload, indent=2, sort_keys=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="hwdiscover-security", description="Unified cross-platform security policy generator")
    parser.add_argument("--db", default="hwdiscover.sqlite3", help="Path to the SQLite database")
    parser.add_argument("--input", help="Path to a hardware/application snapshot JSON file")
    parser.add_argument("--output", help="Write the policy report to this path")
    parser.add_argument("--goal", default="productivity")
    parser.add_argument("--mode", default="balanced")
    parser.add_argument("--format", choices=("text", "json", "yaml"), default="text")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.input:
        secure_service = UnifiedSecurityService.from_json_file(args.input)
        payload = secure_service.generate(goal=args.goal, mode=args.mode)
    else:
        discovery = HardwareDiscoveryService(args.db)
        payload = discovery.generate_unified_security_policy(goal=args.goal, mode=args.mode, apply=False, dry_run=True)

    if args.output:
        Path(args.output).write_text(payload["policy"]["text"], encoding="utf-8")
    if args.format == "text":
        print(payload["policy"]["text"], end="")
    else:
        print(_format_output(payload, args.format))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())