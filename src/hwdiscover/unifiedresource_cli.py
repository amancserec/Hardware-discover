from __future__ import annotations

import argparse
import json
from pathlib import Path

from .service import HardwareDiscoveryService
from .unified_resource_management_service import UnifiedResourceManagementService
from .utils import to_yaml


def _format_output(payload: dict, fmt: str) -> str:
    if fmt == "yaml":
        return to_yaml(payload)
    return json.dumps(payload, indent=2, sort_keys=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="hwdiscover-unifiedresource", description="Unified cross-platform resource management policy generator")
    parser.add_argument("--db", default="hwdiscover.sqlite3", help="Path to the SQLite database")
    subparsers = parser.add_subparsers(dest="command", required=False)

    generate_parser = subparsers.add_parser("generate", help="Generate unified mixed-platform resource policy")
    generate_parser.add_argument("--input", help="Path to a hardware/application snapshot JSON file")
    generate_parser.add_argument("--output", help="Write the policy report to this path")
    generate_parser.add_argument("--goal", default="productivity", help="Goal such as productivity, focus, gaming, creative, study, or communication")
    generate_parser.add_argument("--mode", default="balanced", help="Policy mode such as balanced, performance, battery, or compatibility")
    generate_parser.add_argument("--format", choices=("text", "json", "yaml"), default="text")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    service = HardwareDiscoveryService(args.db)

    if args.command in {None, "generate"}:
        if args.input:
            unified_service = UnifiedResourceManagementService.from_json_file(args.input)
            payload = unified_service.generate(goal=args.goal, mode=args.mode)
        else:
            payload = service.generate_unified_resource_policy(goal=args.goal, mode=args.mode, apply=False, dry_run=True)
        if args.output:
            Path(args.output).write_text(payload["policy"]["text"], encoding="utf-8")
        if args.format == "text":
            print(payload["policy"]["text"], end="")
        else:
            print(_format_output(payload, args.format))
        return 0

    parser.error("Unknown command")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())