from __future__ import annotations

import argparse
import json
from pathlib import Path

from .service import HardwareDiscoveryService
from .utils import to_yaml


def _format_output(payload: dict, fmt: str) -> str:
    if fmt == "yaml":
        return to_yaml(payload)
    return json.dumps(payload, indent=2, sort_keys=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="hwdiscover-ai", description="Prompt-driven project troubleshooting and configuration assistant")
    parser.add_argument("--db", default="hwdiscover.sqlite3", help="Path to the SQLite database")
    parser.add_argument("--prompt", required=True, help="Natural language question or troubleshooting request")
    parser.add_argument("--goal", default="general", help="Optional goal context such as productivity, security, launcher, or compatibility")
    parser.add_argument("--mode", default="balanced", help="Optional mode context such as balanced, performance, compatibility, or security")
    parser.add_argument("--include-files", nargs="*", default=None, help="Optional project-relative files to inspect")
    parser.add_argument("--no-external", action="store_true", help="Disable OpenRouter fallback and use local analysis only")
    parser.add_argument("--external-model", default=None, help="Override OpenRouter model (default from OPENROUTER_MODEL or openai/gpt-4o-mini)")
    parser.add_argument("--autofix", action="store_true", help="Run automated diagnose-and-fix workflow before answering")
    parser.add_argument("--autofix-apply", action="store_true", help="Allow autofix to apply safe runtime recovery actions")
    parser.add_argument("--format", choices=("text", "json", "yaml"), default="text")
    parser.add_argument("--output", help="Write the answer report to this path")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    discovery = HardwareDiscoveryService(args.db)
    payload = discovery.ask_ai_assistant(
        prompt=args.prompt,
        goal=args.goal,
        mode=args.mode,
        include_files=args.include_files,
        use_external=not args.no_external,
        external_model=args.external_model,
        autofix=args.autofix,
        autofix_apply=args.autofix_apply,
    )
    if args.output:
        Path(args.output).write_text(payload["answer"], encoding="utf-8")
    if args.format == "text":
        print(payload["answer"], end="")
    else:
        print(_format_output(payload, args.format))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())