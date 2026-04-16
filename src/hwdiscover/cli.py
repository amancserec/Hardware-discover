from __future__ import annotations

import argparse
import errno
import json
import signal
import sys
from pathlib import Path
from typing import Any

from .api import HardwareAPIServer, start_server
from .application_compatibility_service import ApplicationCompatibilityService
from .bootloader_config_service import BootloaderConfigService
from .cpu_optimization_service import CPUOptimizationService
from .input_control_service import InputControlService
from .memory_management_service import MemoryManagementService
from .network_stack_service import NetworkStackService
from .unified_security_service import UnifiedSecurityService
from .service import HardwareDiscoveryService
from .time_management_service import TimeManagementService
from .unified_resource_management_service import UnifiedResourceManagementService
from .universal_launcher_service import UniversalLauncherService
from .kernel_config_service import KernelConfigService
from .utils import to_yaml


def _format_output(payload: dict[str, Any], fmt: str) -> str:
    if fmt == "yaml":
        return to_yaml(payload)
    return json.dumps(payload, indent=2, sort_keys=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="hwdiscover", description="Hardware discovery and profiling daemon")
    parser.add_argument("--db", default="hwdiscover.sqlite3", help="Path to the SQLite database")
    subparsers = parser.add_subparsers(dest="command", required=True)

    scan_parser = subparsers.add_parser("scan", help="Perform a single hardware scan")
    scan_parser.add_argument("--format", choices=("json", "yaml"), default="json")

    daemon_parser = subparsers.add_parser("daemon", help="Run continuous discovery and monitoring")
    daemon_parser.add_argument("--interval", type=float, default=10.0)
    daemon_parser.add_argument("--api", default="127.0.0.1:8765", help="Optional API bind address host:port")

    serve_parser = subparsers.add_parser("serve", help="Serve the API without the monitoring loop")
    serve_parser.add_argument("--host", default="127.0.0.1")
    serve_parser.add_argument("--port", type=int, default=8765)

    export_parser = subparsers.add_parser("export", help="Write the latest snapshot to a file")
    export_parser.add_argument("--output", required=True)
    export_parser.add_argument("--format", choices=("json", "yaml"), default="json")

    optimize_parser = subparsers.add_parser("optimize", help="Generate an AI-assisted optimization plan")
    optimize_parser.add_argument("--workload", default="productivity")
    optimize_parser.add_argument("--apply", action="store_true", help="Attempt to apply settings when safety allows")
    optimize_parser.add_argument("--format", choices=("json", "yaml"), default="json")

    platform_parser = subparsers.add_parser("platform-profile", help="Show support profile for Windows/Linux/Android/iOS clients")
    platform_parser.add_argument("--format", choices=("json", "yaml"), default="json")

    cpu_parser = subparsers.add_parser("cpuopt", help="Generate a hardware-optimized CPU tuning policy")
    cpu_parser.add_argument("--input", help="Path to a hardware scan JSON snapshot")
    cpu_parser.add_argument("--output", help="Write the policy report to this path")
    cpu_parser.add_argument("--mode", default="performance", help="Policy mode such as performance, compute, gaming, latency, balanced, or battery")
    cpu_parser.add_argument("--format", choices=("text", "json", "yaml"), default="text")

    cpu_daemon_parser = subparsers.add_parser("cpu-daemon", help="Run continuous CPU optimization")
    cpu_daemon_parser.add_argument("--interval", type=float, default=10.0)
    cpu_daemon_parser.add_argument("--mode", default="performance")
    cpu_daemon_parser.add_argument("--apply", action="store_true")
    cpu_daemon_parser.add_argument("--no-dry-run", action="store_true")

    kconfig_parser = subparsers.add_parser("kconfig", help="Generate an optimized Linux kernel .config")
    kconfig_parser.add_argument("--input", help="Path to a hardware scan JSON snapshot")
    kconfig_parser.add_argument("--output", help="Write the generated .config to this path")
    kconfig_parser.add_argument("--format", choices=("text", "json", "yaml"), default="text")

    resource_parser = subparsers.add_parser("resource-control", help="Build or apply dynamic systemd resource policy")
    resource_parser.add_argument("--workload", default="productivity")
    resource_parser.add_argument("--apply", action="store_true", help="Apply policy to systemd slices")
    resource_parser.add_argument("--no-dry-run", action="store_true", help="Disable dry-run for set-property actions")
    resource_parser.add_argument("--format", choices=("json", "yaml"), default="json")

    resource_daemon_parser = subparsers.add_parser("resource-daemon", help="Run continuous resource rebalancing")
    resource_daemon_parser.add_argument("--interval", type=float, default=10.0)
    resource_daemon_parser.add_argument("--workload", default="productivity")
    resource_daemon_parser.add_argument("--apply", action="store_true")
    resource_daemon_parser.add_argument("--no-dry-run", action="store_true")

    boot_parser = subparsers.add_parser("bootconfig", help="Generate hardware-aware bootloader configuration")
    boot_parser.add_argument("--input", help="Path to a hardware scan JSON snapshot")
    boot_parser.add_argument("--grub-output", help="Write generated grub.cfg text to this path")
    boot_parser.add_argument("--systemd-boot-dir", help="Write systemd-boot entry files into this directory")
    boot_parser.add_argument("--format", choices=("text", "json", "yaml"), default="text")

    secureboot_parser = subparsers.add_parser("secureboot", help="Generate hardware-enhanced secure boot policy")
    secureboot_parser.add_argument("--input", help="Path to a hardware scan JSON snapshot")
    secureboot_parser.add_argument("--output", help="Write the policy report to this path")
    secureboot_parser.add_argument("--format", choices=("text", "json", "yaml"), default="text")

    input_parser = subparsers.add_parser("inputcontrol", help="Generate adaptive input device control policy")
    input_parser.add_argument("--input", help="Path to a hardware scan JSON snapshot")
    input_parser.add_argument("--output", help="Write the policy report to this path")
    input_parser.add_argument("--mode", default="focus", help="Policy mode such as focus, gaming, creative, or accessibility")
    input_parser.add_argument("--format", choices=("text", "json", "yaml"), default="text")

    input_daemon_parser = subparsers.add_parser("input-daemon", help="Run continuous adaptive input control")
    input_daemon_parser.add_argument("--interval", type=float, default=10.0)
    input_daemon_parser.add_argument("--mode", default="focus")
    input_daemon_parser.add_argument("--apply", action="store_true")
    input_daemon_parser.add_argument("--no-dry-run", action="store_true")

    network_parser = subparsers.add_parser("networkstack", help="Generate a hardware-optimized network stack policy")
    network_parser.add_argument("--input", help="Path to a hardware scan JSON snapshot")
    network_parser.add_argument("--output", help="Write the policy report to this path")
    network_parser.add_argument("--mode", default="balanced", help="Policy mode such as balanced, throughput, latency, wifi, mobile, battery, server, or gaming")
    network_parser.add_argument("--format", choices=("text", "json", "yaml"), default="text")

    network_daemon_parser = subparsers.add_parser("network-daemon", help="Run continuous network stack optimization")
    network_daemon_parser.add_argument("--interval", type=float, default=10.0)
    network_daemon_parser.add_argument("--mode", default="balanced")
    network_daemon_parser.add_argument("--apply", action="store_true")
    network_daemon_parser.add_argument("--no-dry-run", action="store_true")

    time_parser = subparsers.add_parser("timecontrol", help="Generate hardware-aware time management policy")
    time_parser.add_argument("--input", help="Path to a hardware scan JSON snapshot")
    time_parser.add_argument("--output", help="Write the policy report to this path")
    time_parser.add_argument("--mode", default="focus", help="Policy mode such as focus, battery, gaming, compute, or meeting")
    time_parser.add_argument("--format", choices=("text", "json", "yaml"), default="text")

    memory_parser = subparsers.add_parser("memoryopt", help="Generate hardware-aware memory management policy")
    memory_parser.add_argument("--input", help="Path to a hardware scan JSON snapshot")
    memory_parser.add_argument("--output", help="Write the policy report to this path")
    memory_parser.add_argument("--mode", default="balanced", help="Policy mode such as balanced, performance, compute, latency, battery, or server")
    memory_parser.add_argument("--format", choices=("text", "json", "yaml"), default="text")

    memory_daemon_parser = subparsers.add_parser("memory-daemon", help="Run continuous memory management tuning")
    memory_daemon_parser.add_argument("--interval", type=float, default=10.0)
    memory_daemon_parser.add_argument("--mode", default="balanced")
    memory_daemon_parser.add_argument("--apply", action="store_true")
    memory_daemon_parser.add_argument("--no-dry-run", action="store_true")

    appcompat_parser = subparsers.add_parser("appcompat", help="Generate universal application compatibility policy")
    appcompat_parser.add_argument("--input", help="Path to a hardware/application snapshot JSON file")
    appcompat_parser.add_argument("--output", help="Write the policy report to this path")
    appcompat_parser.add_argument("--goal", default="productivity", help="Application goal such as productivity, focus, gaming, creative, study, or communication")
    appcompat_parser.add_argument("--mode", default="balanced", help="Policy mode such as balanced, performance, compatibility, battery, or gaming")
    appcompat_parser.add_argument("--format", choices=("text", "json", "yaml"), default="text")

    appcompat_daemon_parser = subparsers.add_parser("appcompat-daemon", help="Run continuous application compatibility enforcement")
    appcompat_daemon_parser.add_argument("--interval", type=float, default=10.0)
    appcompat_daemon_parser.add_argument("--goal", default="productivity")
    appcompat_daemon_parser.add_argument("--mode", default="balanced")
    appcompat_daemon_parser.add_argument("--apply", action="store_true")
    appcompat_daemon_parser.add_argument("--no-dry-run", action="store_true")

    unified_resource_parser = subparsers.add_parser("unified-resource", help="Generate a unified mixed Linux/Windows/Android resource policy")
    unified_resource_parser.add_argument("--input", help="Path to a hardware/application snapshot JSON file")
    unified_resource_parser.add_argument("--output", help="Write the policy report to this path")
    unified_resource_parser.add_argument("--goal", default="productivity", help="Application goal such as productivity, focus, gaming, creative, study, or communication")
    unified_resource_parser.add_argument("--mode", default="balanced", help="Policy mode such as balanced, performance, compatibility, battery, or gaming")
    unified_resource_parser.add_argument("--apply", action="store_true")
    unified_resource_parser.add_argument("--no-dry-run", action="store_true")
    unified_resource_parser.add_argument("--format", choices=("text", "json", "yaml"), default="text")

    unified_resource_daemon_parser = subparsers.add_parser("unified-resource-daemon", help="Run continuous unified mixed-platform resource management")
    unified_resource_daemon_parser.add_argument("--interval", type=float, default=10.0)
    unified_resource_daemon_parser.add_argument("--goal", default="productivity")
    unified_resource_daemon_parser.add_argument("--mode", default="balanced")
    unified_resource_daemon_parser.add_argument("--apply", action="store_true")
    unified_resource_daemon_parser.add_argument("--no-dry-run", action="store_true")

    launcher_parser = subparsers.add_parser("launcher", help="Generate a universal cross-platform application launcher policy")
    launcher_parser.add_argument("--input", help="Path to a hardware/application snapshot JSON file")
    launcher_parser.add_argument("--output", help="Write the policy report to this path")
    launcher_parser.add_argument("--goal", default="productivity")
    launcher_parser.add_argument("--mode", default="balanced")
    launcher_parser.add_argument("--query", default="", help="Search query for launcher filtering")
    launcher_parser.add_argument("--category", default="", help="Optional category filter")
    launcher_parser.add_argument("--platform", default="", help="Optional platform filter")
    launcher_parser.add_argument("--limit", type=int, default=30)
    launcher_parser.add_argument("--apply", action="store_true")
    launcher_parser.add_argument("--no-dry-run", action="store_true")
    launcher_parser.add_argument("--format", choices=("text", "json", "yaml"), default="text")

    launcher_daemon_parser = subparsers.add_parser("launcher-daemon", help="Run continuous universal launcher optimization")
    launcher_daemon_parser.add_argument("--interval", type=float, default=10.0)
    launcher_daemon_parser.add_argument("--goal", default="productivity")
    launcher_daemon_parser.add_argument("--mode", default="balanced")
    launcher_daemon_parser.add_argument("--query", default="")
    launcher_daemon_parser.add_argument("--category", default="")
    launcher_daemon_parser.add_argument("--platform", default="")
    launcher_daemon_parser.add_argument("--limit", type=int, default=30)
    launcher_daemon_parser.add_argument("--apply", action="store_true")
    launcher_daemon_parser.add_argument("--no-dry-run", action="store_true")

    security_parser = subparsers.add_parser("security", help="Generate unified cross-platform security policy")
    security_parser.add_argument("--input", help="Path to a hardware/application snapshot JSON file")
    security_parser.add_argument("--output", help="Write the policy report to this path")
    security_parser.add_argument("--goal", default="productivity")
    security_parser.add_argument("--mode", default="balanced")
    security_parser.add_argument("--apply", action="store_true")
    security_parser.add_argument("--no-dry-run", action="store_true")
    security_parser.add_argument("--format", choices=("text", "json", "yaml"), default="text")

    security_daemon_parser = subparsers.add_parser("security-daemon", help="Run continuous unified security enforcement")
    security_daemon_parser.add_argument("--interval", type=float, default=10.0)
    security_daemon_parser.add_argument("--goal", default="productivity")
    security_daemon_parser.add_argument("--mode", default="balanced")
    security_daemon_parser.add_argument("--apply", action="store_true")
    security_daemon_parser.add_argument("--no-dry-run", action="store_true")

    ai_parser = subparsers.add_parser("ai", help="Prompt-driven project troubleshooting and configuration assistant")
    ai_parser.add_argument("--prompt", required=True, help="Natural language question or troubleshooting request")
    ai_parser.add_argument("--goal", default="general", help="Optional goal context such as productivity, security, launcher, or compatibility")
    ai_parser.add_argument("--mode", default="balanced", help="Optional mode context such as balanced, performance, compatibility, or security")
    ai_parser.add_argument("--include-files", nargs="*", default=None, help="Optional project-relative files to inspect")
    ai_parser.add_argument("--no-external", action="store_true", help="Disable OpenRouter fallback and use local analysis only")
    ai_parser.add_argument("--external-model", default=None, help="Override OpenRouter model (default from OPENROUTER_MODEL or openai/gpt-4o-mini)")
    ai_parser.add_argument("--autofix", action="store_true", help="Run automated diagnose-and-fix workflow before answering")
    ai_parser.add_argument("--autofix-apply", action="store_true", help="Allow autofix to apply safe runtime recovery actions")
    ai_parser.add_argument("--format", choices=("text", "json", "yaml"), default="text")
    ai_parser.add_argument("--output", help="Write the answer report to this path")

    self_heal_parser = subparsers.add_parser("self-heal", help="Run a command, capture errors, and invoke AI autofix workflow")
    self_heal_parser.add_argument("--run", required=True, help="Shell command to execute and diagnose")
    self_heal_parser.add_argument("--goal", default="general")
    self_heal_parser.add_argument("--mode", default="balanced")
    self_heal_parser.add_argument("--no-external", action="store_true", help="Disable OpenRouter fallback and use local analysis only")
    self_heal_parser.add_argument("--external-model", default=None, help="Override OpenRouter model")
    self_heal_parser.add_argument("--autofix-apply", action="store_true", help="Allow runtime autofix actions")
    self_heal_parser.add_argument("--timeout", type=int, default=120, help="Command timeout in seconds")
    self_heal_parser.add_argument("--format", choices=("text", "json", "yaml"), default="json")
    self_heal_parser.add_argument("--output", help="Write the report to this path")

    time_daemon_parser = subparsers.add_parser("time-daemon", help="Run continuous adaptive time management")
    time_daemon_parser.add_argument("--interval", type=float, default=10.0)
    time_daemon_parser.add_argument("--mode", default="focus")
    time_daemon_parser.add_argument("--apply", action="store_true")
    time_daemon_parser.add_argument("--no-dry-run", action="store_true")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    service = HardwareDiscoveryService(args.db)

    if args.command == "scan":
        payload = service.discover()
        print(_format_output(payload, args.format))
        return 0

    if args.command == "export":
        payload = service.latest_snapshot or service.discover()
        output_path = Path(args.output)
        output_path.write_text(_format_output(payload, args.format), encoding="utf-8")
        return 0

    if args.command == "optimize":
        payload = service.optimize(workload=args.workload, apply=args.apply)
        print(_format_output(payload, args.format))
        return 0

    if args.command == "platform-profile":
        payload = service.platform_profile()
        print(_format_output(payload, args.format))
        return 0

    if args.command == "cpuopt":
        if args.input:
            cpu_service = CPUOptimizationService.from_json_file(args.input)
            payload = cpu_service.generate(mode=args.mode)
        else:
            payload = service.generate_cpu_optimization_policy(mode=args.mode, apply=False, dry_run=True)
        if args.output:
            Path(args.output).write_text(payload["policy"]["text"], encoding="utf-8")
        if args.format == "text":
            print(payload["policy"]["text"], end="")
        else:
            print(_format_output(payload, args.format))
        return 0

    if args.command == "kconfig":
        if args.input:
            from .kernel_config_service import KernelConfigService as SnapshotKernelConfigService

            config_service = SnapshotKernelConfigService.from_json_file(args.input)
        else:
            config_service = KernelConfigService(service.latest_snapshot or service.discover())
        payload = config_service.generate()
        if args.output:
            Path(args.output).write_text(payload["text"], encoding="utf-8")
        if args.format == "text":
            print(payload["text"], end="")
        else:
            print(_format_output(payload, args.format))
        return 0

    if args.command == "resource-control":
        payload = service.resource_rebalance(
            workload=args.workload,
            apply=args.apply,
            dry_run=not args.no_dry_run,
        )
        print(_format_output(payload, args.format))
        return 0

    if args.command == "resource-daemon":
        stop_requested = False

        def _stop(_signum: int, _frame: Any) -> None:
            nonlocal stop_requested
            stop_requested = True
            service.stop()

        signal.signal(signal.SIGINT, _stop)
        signal.signal(signal.SIGTERM, _stop)
        try:
            while not stop_requested:
                service.discover()
                service.resource_rebalance(
                    workload=args.workload,
                    apply=args.apply,
                    dry_run=not args.no_dry_run,
                )
                service._stop_event.wait(args.interval)
        finally:
            service.stop()
        return 0

    if args.command == "cpu-daemon":
        stop_requested = False

        def _stop(_signum: int, _frame: Any) -> None:
            nonlocal stop_requested
            stop_requested = True
            service.stop()

        signal.signal(signal.SIGINT, _stop)
        signal.signal(signal.SIGTERM, _stop)
        try:
            while not stop_requested:
                service.discover()
                service.generate_cpu_optimization_policy(
                    mode=args.mode,
                    apply=args.apply,
                    dry_run=not args.no_dry_run,
                )
                service._stop_event.wait(args.interval)
        finally:
            service.stop()
        return 0

    if args.command == "bootconfig":
        if args.input:
            config_service = BootloaderConfigService.from_json_file(args.input)
            payload = config_service.generate()
        else:
            payload = service.generate_bootloader_config()
            config_service = BootloaderConfigService(service.latest_snapshot or service.discover())
        if args.grub_output:
            Path(args.grub_output).write_text(payload["grub_cfg"], encoding="utf-8")
        if args.systemd_boot_dir:
            out_dir = Path(args.systemd_boot_dir)
            out_dir.mkdir(parents=True, exist_ok=True)
            for file_name, content in payload.get("systemd_boot_entries", {}).items():
                (out_dir / file_name).write_text(content, encoding="utf-8")
        if args.format == "text":
            print(payload["grub_cfg"], end="")
        else:
            print(_format_output(payload, args.format))
        return 0

    if args.command == "secureboot":
        if args.input:
            from .secure_boot_service import SecureBootService as SnapshotSecureBootService

            secure_service = SnapshotSecureBootService.from_json_file(args.input)
            payload = secure_service.generate()
        else:
            payload = service.generate_secure_boot_policy()
        if args.output:
            Path(args.output).write_text(payload["text"], encoding="utf-8")
        if args.format == "text":
            print(payload["text"], end="")
        else:
            print(_format_output(payload, args.format))
        return 0

    if args.command == "inputcontrol":
        if args.input:
            secure_service = InputControlService.from_json_file(args.input)
            payload = secure_service.generate(mode=args.mode)
        else:
            payload = service.generate_input_control_policy(mode=args.mode, apply=False, dry_run=True)
        if args.output:
            Path(args.output).write_text(payload["policy"]["text"], encoding="utf-8")
        if args.format == "text":
            print(payload["policy"]["text"], end="")
        else:
            print(_format_output(payload, args.format))
        return 0

    if args.command == "input-daemon":
        stop_requested = False

        def _stop(_signum: int, _frame: Any) -> None:
            nonlocal stop_requested
            stop_requested = True
            service.stop()

        signal.signal(signal.SIGINT, _stop)
        signal.signal(signal.SIGTERM, _stop)
        try:
            while not stop_requested:
                service.discover()
                service.generate_input_control_policy(
                    mode=args.mode,
                    apply=args.apply,
                    dry_run=not args.no_dry_run,
                )
                service._stop_event.wait(args.interval)
        finally:
            service.stop()
        return 0

    if args.command == "networkstack":
        if args.input:
            network_service = NetworkStackService.from_json_file(args.input)
            payload = network_service.generate(mode=args.mode)
        else:
            payload = service.generate_network_stack_policy(mode=args.mode, apply=False, dry_run=True)
        if args.output:
            Path(args.output).write_text(payload["policy"]["text"], encoding="utf-8")
        if args.format == "text":
            print(payload["policy"]["text"], end="")
        else:
            print(_format_output(payload, args.format))
        return 0

    if args.command == "network-daemon":
        stop_requested = False

        def _stop(_signum: int, _frame: Any) -> None:
            nonlocal stop_requested
            stop_requested = True
            service.stop()

        signal.signal(signal.SIGINT, _stop)
        signal.signal(signal.SIGTERM, _stop)
        try:
            while not stop_requested:
                service.discover()
                service.generate_network_stack_policy(
                    mode=args.mode,
                    apply=args.apply,
                    dry_run=not args.no_dry_run,
                )
                service._stop_event.wait(args.interval)
        finally:
            service.stop()
        return 0

    if args.command == "timecontrol":
        if args.input:
            time_service = TimeManagementService.from_json_file(args.input)
            payload = time_service.generate(mode=args.mode)
        else:
            payload = service.generate_time_policy(mode=args.mode, apply=False, dry_run=True)
        if args.output:
            Path(args.output).write_text(payload["policy"]["text"], encoding="utf-8")
        if args.format == "text":
            print(payload["policy"]["text"], end="")
        else:
            print(_format_output(payload, args.format))
        return 0

    if args.command == "memoryopt":
        if args.input:
            memory_service = MemoryManagementService.from_json_file(args.input)
            payload = memory_service.generate(mode=args.mode)
        else:
            payload = service.generate_memory_management_policy(mode=args.mode, apply=False, dry_run=True)
        if args.output:
            Path(args.output).write_text(payload["policy"]["text"], encoding="utf-8")
        if args.format == "text":
            print(payload["policy"]["text"], end="")
        else:
            print(_format_output(payload, args.format))
        return 0

    if args.command == "memory-daemon":
        stop_requested = False

        def _stop(_signum: int, _frame: Any) -> None:
            nonlocal stop_requested
            stop_requested = True
            service.stop()

        signal.signal(signal.SIGINT, _stop)
        signal.signal(signal.SIGTERM, _stop)
        try:
            while not stop_requested:
                service.discover()
                service.generate_memory_management_policy(
                    mode=args.mode,
                    apply=args.apply,
                    dry_run=not args.no_dry_run,
                )
                service._stop_event.wait(args.interval)
        finally:
            service.stop()
        return 0

    if args.command == "appcompat":
        if args.input:
            compat_service = ApplicationCompatibilityService.from_json_file(args.input)
            payload = compat_service.generate(goal=args.goal, mode=args.mode)
        else:
            payload = service.generate_application_compatibility_policy(goal=args.goal, mode=args.mode, apply=False, dry_run=True)
        if args.output:
            Path(args.output).write_text(payload["policy"]["text"], encoding="utf-8")
        if args.format == "text":
            print(payload["policy"]["text"], end="")
        else:
            print(_format_output(payload, args.format))
        return 0

    if args.command == "appcompat-daemon":
        stop_requested = False

        def _stop(_signum: int, _frame: Any) -> None:
            nonlocal stop_requested
            stop_requested = True
            service.stop()

        signal.signal(signal.SIGINT, _stop)
        signal.signal(signal.SIGTERM, _stop)
        try:
            while not stop_requested:
                service.discover()
                service.generate_application_compatibility_policy(
                    goal=args.goal,
                    mode=args.mode,
                    apply=args.apply,
                    dry_run=not args.no_dry_run,
                )
                service._stop_event.wait(args.interval)
        finally:
            service.stop()
        return 0

    if args.command == "unified-resource":
        if args.input:
            unified_service = UnifiedResourceManagementService.from_json_file(args.input)
            payload = unified_service.generate(goal=args.goal, mode=args.mode)
        else:
            payload = service.generate_unified_resource_policy(
                goal=args.goal,
                mode=args.mode,
                apply=args.apply,
                dry_run=not args.no_dry_run,
            )
        if args.output:
            Path(args.output).write_text(payload["policy"]["text"], encoding="utf-8")
        if args.format == "text":
            print(payload["policy"]["text"], end="")
        else:
            print(_format_output(payload, args.format))
        return 0

    if args.command == "unified-resource-daemon":
        stop_requested = False

        def _stop(_signum: int, _frame: Any) -> None:
            nonlocal stop_requested
            stop_requested = True
            service.stop()

        signal.signal(signal.SIGINT, _stop)
        signal.signal(signal.SIGTERM, _stop)
        try:
            while not stop_requested:
                service.discover()
                service.generate_unified_resource_policy(
                    goal=args.goal,
                    mode=args.mode,
                    apply=args.apply,
                    dry_run=not args.no_dry_run,
                )
                service._stop_event.wait(args.interval)
        finally:
            service.stop()
        return 0

    if args.command == "launcher":
        if args.input:
            launcher_service = UniversalLauncherService.from_json_file(args.input)
            payload = launcher_service.generate(
                goal=args.goal,
                mode=args.mode,
                query=args.query,
                category=args.category,
                platform=args.platform,
                limit=args.limit,
            )
        else:
            payload = service.generate_universal_launcher_policy(
                goal=args.goal,
                mode=args.mode,
                query=args.query,
                category=args.category,
                platform=args.platform,
                limit=args.limit,
                apply=args.apply,
                dry_run=not args.no_dry_run,
            )
        if args.output:
            Path(args.output).write_text(payload["policy"]["text"], encoding="utf-8")
        if args.format == "text":
            print(payload["policy"]["text"], end="")
        else:
            print(_format_output(payload, args.format))
        return 0

    if args.command == "launcher-daemon":
        stop_requested = False

        def _stop(_signum: int, _frame: Any) -> None:
            nonlocal stop_requested
            stop_requested = True
            service.stop()

        signal.signal(signal.SIGINT, _stop)
        signal.signal(signal.SIGTERM, _stop)
        try:
            while not stop_requested:
                service.discover()
                service.generate_universal_launcher_policy(
                    goal=args.goal,
                    mode=args.mode,
                    query=args.query,
                    category=args.category,
                    platform=args.platform,
                    limit=args.limit,
                    apply=args.apply,
                    dry_run=not args.no_dry_run,
                )
                service._stop_event.wait(args.interval)
        finally:
            service.stop()
        return 0

    if args.command == "security":
        if args.input:
            security_service = UnifiedSecurityService.from_json_file(args.input)
            payload = security_service.generate(goal=args.goal, mode=args.mode)
        else:
            payload = service.generate_unified_security_policy(
                goal=args.goal,
                mode=args.mode,
                apply=args.apply,
                dry_run=not args.no_dry_run,
            )
        if args.output:
            Path(args.output).write_text(payload["policy"]["text"], encoding="utf-8")
        if args.format == "text":
            print(payload["policy"]["text"], end="")
        else:
            print(_format_output(payload, args.format))
        return 0

    if args.command == "security-daemon":
        stop_requested = False

        def _stop(_signum: int, _frame: Any) -> None:
            nonlocal stop_requested
            stop_requested = True
            service.stop()

        signal.signal(signal.SIGINT, _stop)
        signal.signal(signal.SIGTERM, _stop)
        try:
            while not stop_requested:
                service.discover()
                service.generate_unified_security_policy(
                    goal=args.goal,
                    mode=args.mode,
                    apply=args.apply,
                    dry_run=not args.no_dry_run,
                )
                service._stop_event.wait(args.interval)
        finally:
            service.stop()
        return 0

    if args.command == "ai":
        payload = service.ask_ai_assistant(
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

    if args.command == "self-heal":
        payload = service.self_heal_command(
            command=args.run,
            goal=args.goal,
            mode=args.mode,
            use_external=not args.no_external,
            external_model=args.external_model,
            apply_changes=args.autofix_apply,
            timeout_seconds=args.timeout,
        )
        if args.output:
            Path(args.output).write_text(_format_output(payload, args.format), encoding="utf-8")
        if args.format == "text":
            answer = payload.get("assistant", {}).get("answer", "")
            print(answer, end="" if answer.endswith("\n") else "\n")
        else:
            print(_format_output(payload, args.format))
        return 0

    if args.command == "time-daemon":
        stop_requested = False

        def _stop(_signum: int, _frame: Any) -> None:
            nonlocal stop_requested
            stop_requested = True
            service.stop()

        signal.signal(signal.SIGINT, _stop)
        signal.signal(signal.SIGTERM, _stop)
        try:
            while not stop_requested:
                service.discover()
                service.generate_time_policy(
                    mode=args.mode,
                    apply=args.apply,
                    dry_run=not args.no_dry_run,
                )
                service._stop_event.wait(args.interval)
        finally:
            service.stop()
        return 0

    if args.command == "serve":
        try:
            server = HardwareAPIServer((args.host, args.port), service)
        except OSError as exc:
            if exc.errno in {errno.EADDRINUSE, 10048}:
                print(
                    f"Address {args.host}:{args.port} is already in use. "
                    "Stop the existing process or choose a different port.",
                    file=sys.stderr,
                )
                return 2
            raise
        start_server(server)
        return 0

    if args.command == "daemon":
        api_host, api_port = args.api.split(":", 1)
        try:
            server = HardwareAPIServer((api_host, int(api_port)), service)
        except OSError as exc:
            if exc.errno in {errno.EADDRINUSE, 10048}:
                print(
                    f"Address {api_host}:{api_port} is already in use. "
                    "Stop the existing process or run with --api <host:new_port>.",
                    file=sys.stderr,
                )
                return 2
            raise
        import threading

        api_thread = threading.Thread(target=start_server, args=(server,), daemon=True)
        api_thread.start()
        stop_requested = False

        def _stop(_signum: int, _frame: Any) -> None:
            nonlocal stop_requested
            stop_requested = True
            service.stop()
            server.shutdown()

        signal.signal(signal.SIGINT, _stop)
        signal.signal(signal.SIGTERM, _stop)
        try:
            while not stop_requested:
                service.discover()
                service.monitor_once()
                service._stop_event.wait(args.interval)
        finally:
            service.stop()
            server.shutdown()
            if api_thread is not None:
                api_thread.join(timeout=2.0)
        return 0

    parser.error("Unknown command")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
