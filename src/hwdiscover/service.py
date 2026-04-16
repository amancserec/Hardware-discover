from __future__ import annotations

import json
import os
import subprocess
import threading
import time
from datetime import datetime, timezone
from typing import Any

from .benchmarks import run_all_benchmarks
from .bootloader_config_service import BootloaderConfigService
from .application_compatibility import ApplicationCompatibilityEngine
from .collectors import collect_health, collect_inventory
from .database import HardwareDatabase, build_fingerprint
from .kernel_config_service import KernelConfigService
from .models import HardwareSnapshot
from .optimizer import OptimizationEngine, OptimizationResult
from .cpu_optimization import CPUOptimizationEngine
from .input_control import InputControlEngine
from .network_stack import NetworkStackEngine
from .time_management import TimeManagementEngine
from .resource_control import ResourceDecision, SystemdResourceController
from .secure_boot_service import SecureBootService
from .ai_assistant import ask_project_ai
from .platform_targets import build_platform_profiles
from .unified_security import UnifiedSecurityEngine
from .unified_resource_management import UnifiedResourceManagementEngine
from .universal_launcher import UniversalLauncherEngine
from .utils import system_summary


class HardwareDiscoveryService:
    def __init__(self, db_path: str = "hwdiscover.sqlite3") -> None:
        self.database = HardwareDatabase(db_path)
        self.optimizer = OptimizationEngine(self.database)
        self.cpu_controller = CPUOptimizationEngine(self.database, apply_changes=False, dry_run=True)
        self.resource_controller = SystemdResourceController(self.database, apply_changes=False, dry_run=True)
        self.input_controller = InputControlEngine(self.database, apply_changes=False, dry_run=True)
        self.network_controller = NetworkStackEngine(self.database, apply_changes=False, dry_run=True)
        self.time_controller = TimeManagementEngine(self.database, apply_changes=False, dry_run=True)
        self._stop_event = threading.Event()
        self._lock = threading.Lock()
        self._latest_snapshot: dict[str, Any] | None = self.database.latest_snapshot()

    @property
    def latest_snapshot(self) -> dict[str, Any] | None:
        with self._lock:
            if self._latest_snapshot is not None:
                return self._latest_snapshot
        return self.database.latest_snapshot()

    def discover(self) -> dict[str, Any]:
        inventory = collect_inventory()
        health = collect_health()
        benchmarks = run_all_benchmarks(inventory)
        system = system_summary()
        snapshot_payload = {
            "system": system,
            "inventory": inventory,
            "benchmarks": benchmarks,
            "health": health,
            "baselines": self.database.latest_baselines(),
            "alerts": self._derive_alerts(inventory, health, benchmarks),
        }
        snapshot_payload["fingerprint"] = build_fingerprint(snapshot_payload)
        snapshot = HardwareSnapshot(
            fingerprint=snapshot_payload["fingerprint"],
            collected_at=datetime.now(timezone.utc).isoformat(),
            system=system,
            inventory=inventory,
            benchmarks=benchmarks,
            health=health,
            baselines=self.database.latest_baselines(),
            alerts=snapshot_payload["alerts"],
        )
        self.database.save_snapshot(snapshot)
        self._refresh_baselines(snapshot)
        self.database.save_optimization_profile("default", self._build_optimization_profile(snapshot_payload))
        with self._lock:
            self._latest_snapshot = snapshot.to_dict()
        return snapshot.to_dict()

    def rescan(self) -> dict[str, Any]:
        return self.discover()

    def stop(self) -> None:
        self._stop_event.set()

    def run(self, interval_seconds: float = 10.0) -> None:
        while not self._stop_event.is_set():
            self.discover()
            self._stop_event.wait(interval_seconds)

    def run_with_api(self, host: str, port: int, interval_seconds: float = 10.0) -> None:
        from .api import HardwareAPIServer, start_server

        server = HardwareAPIServer((host, port), self)
        api_thread = threading.Thread(target=start_server, args=(server,), daemon=True)
        api_thread.start()
        try:
            self.run(interval_seconds=interval_seconds)
        finally:
            server.shutdown()
            api_thread.join(timeout=2.0)

    def export(self) -> dict[str, Any]:
        snapshot = self.latest_snapshot or self.discover()
        return snapshot

    def generate_kernel_config(self) -> dict[str, Any]:
        snapshot = self.latest_snapshot or self.discover()
        return KernelConfigService(snapshot).generate()

    def generate_cpu_optimization_policy(self, mode: str = "performance", apply: bool = False, dry_run: bool = True) -> dict[str, Any]:
        snapshot = self.latest_snapshot or self.discover()
        self.cpu_controller.apply_changes = apply
        self.cpu_controller.dry_run = dry_run
        decision = self.cpu_controller.decide(snapshot, mode=mode)
        payload = decision.to_dict()
        self.database.append_history(
            "cpu_policy",
            {
                "mode": mode,
                "applied": payload["applied"],
                "dry_run": payload["dry_run"],
                "governor": payload["policy"].get("tuning", {}).get("governor"),
                "vectorization": payload["policy"].get("architecture", {}).get("vectorization_bias"),
                "regression": payload["policy"].get("regression", {}),
            },
        )
        return payload

    def generate_memory_management_policy(self, mode: str = "balanced", apply: bool = False, dry_run: bool = True) -> dict[str, Any]:
        snapshot = self.latest_snapshot or self.discover()
        from .memory_management import MemoryManagementEngine

        engine = MemoryManagementEngine(self.database, apply_changes=apply, dry_run=dry_run)
        decision = engine.decide(snapshot, mode=mode)
        payload = decision.to_dict()
        return payload

    def generate_application_compatibility_policy(self, goal: str = "productivity", mode: str = "balanced", apply: bool = False, dry_run: bool = True) -> dict[str, Any]:
        snapshot = self.latest_snapshot or self.discover()
        engine = ApplicationCompatibilityEngine(self.database, apply_changes=apply, dry_run=dry_run)
        decision = engine.decide(snapshot, goal=goal, mode=mode)
        payload = decision.to_dict()
        return payload

    def generate_unified_resource_policy(self, goal: str = "productivity", mode: str = "balanced", apply: bool = False, dry_run: bool = True) -> dict[str, Any]:
        snapshot = self.latest_snapshot or self.discover()
        engine = UnifiedResourceManagementEngine(self.database, apply_changes=apply, dry_run=dry_run)
        decision = engine.decide(snapshot, goal=goal, mode=mode)
        payload = decision.to_dict()
        return payload

    def generate_universal_launcher_policy(
        self,
        goal: str = "productivity",
        mode: str = "balanced",
        query: str = "",
        category: str = "",
        platform: str = "",
        limit: int = 30,
        apply: bool = False,
        dry_run: bool = True,
    ) -> dict[str, Any]:
        snapshot = self.latest_snapshot or self.discover()
        engine = UniversalLauncherEngine(self.database, apply_changes=apply, dry_run=dry_run)
        decision = engine.decide(
            snapshot,
            goal=goal,
            mode=mode,
            query=query,
            category=category,
            platform=platform,
            limit=limit,
        )
        payload = decision.to_dict()
        return payload

    def generate_unified_security_policy(self, goal: str = "productivity", mode: str = "balanced", apply: bool = False, dry_run: bool = True) -> dict[str, Any]:
        snapshot = self.latest_snapshot or self.discover()
        engine = UnifiedSecurityEngine(self.database, apply_changes=apply, dry_run=dry_run)
        decision = engine.decide(snapshot, goal=goal, mode=mode)
        payload = decision.to_dict()
        return payload

    def platform_profile(self) -> dict[str, Any]:
        payload = build_platform_profiles()
        payload["api_available"] = True
        payload["latest_snapshot_available"] = self.latest_snapshot is not None
        return payload

    def ask_ai_assistant(
        self,
        prompt: str,
        goal: str = "general",
        mode: str = "balanced",
        include_files: list[str] | None = None,
        use_external: bool = True,
        external_model: str | None = None,
        autofix: bool = False,
        autofix_apply: bool = False,
    ) -> dict[str, Any]:
        payload = ask_project_ai(
            self.database,
            prompt=prompt,
            goal=goal,
            mode=mode,
            include_files=include_files,
            use_external=use_external,
            external_model=external_model,
        )
        if autofix:
            report = self._run_ai_autofix(apply_changes=autofix_apply)
            payload["autofix"] = report
            payload["context"]["autofix_enabled"] = True
            payload["context"]["autofix_apply"] = autofix_apply
            summary = report.get("summary", "Autofix completed.")
            payload["answer"] = payload["answer"].rstrip() + "\n\nAutofix summary:\n- " + summary + "\n"
        return payload

    def self_heal_command(
        self,
        command: str,
        goal: str = "general",
        mode: str = "balanced",
        use_external: bool = True,
        external_model: str | None = None,
        apply_changes: bool = False,
        timeout_seconds: int = 120,
    ) -> dict[str, Any]:
        execution: dict[str, Any] = {
            "command": command,
            "timeout_seconds": timeout_seconds,
        }
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=max(timeout_seconds, 1),
            )
            execution.update(
                {
                    "exit_code": result.returncode,
                    "stdout_tail": (result.stdout or "")[-4000:],
                    "stderr_tail": (result.stderr or "")[-4000:],
                    "timed_out": False,
                }
            )
        except subprocess.TimeoutExpired as exc:
            execution.update(
                {
                    "exit_code": None,
                    "stdout_tail": (exc.stdout or "")[-4000:] if isinstance(exc.stdout, str) else "",
                    "stderr_tail": (exc.stderr or "")[-4000:] if isinstance(exc.stderr, str) else "",
                    "timed_out": True,
                }
            )

        prompt = (
            "Self-heal request for hwdiscover. Diagnose the command result, identify likely root cause, "
            "and suggest safe remediation. If possible, apply available autofix workflow.\n\n"
            f"Executed command: {execution['command']}\n"
            f"Exit code: {execution.get('exit_code')}\n"
            f"Timed out: {execution.get('timed_out')}\n"
            f"STDERR:\n{execution.get('stderr_tail', '')}\n\n"
            f"STDOUT:\n{execution.get('stdout_tail', '')}"
        )
        assistant = self.ask_ai_assistant(
            prompt=prompt,
            goal=goal,
            mode=mode,
            use_external=use_external,
            external_model=external_model,
            autofix=True,
            autofix_apply=apply_changes,
        )
        return {
            "command_result": execution,
            "assistant": assistant,
        }

    def _run_ai_autofix(self, apply_changes: bool = False) -> dict[str, Any]:
        steps: list[dict[str, Any]] = []

        def _record_step(name: str, ok: bool, details: str) -> None:
            steps.append({"name": name, "status": "ok" if ok else "failed", "details": details})

        try:
            latest = self.latest_snapshot
            if latest is None:
                self.discover()
                _record_step("discover", True, "Generated a fresh hardware snapshot.")
            else:
                _record_step("discover", True, "Latest snapshot already exists.")
        except KeyboardInterrupt:
            _record_step("discover", False, "Discovery interrupted by user.")
            return {
                "enabled": True,
                "applied": apply_changes,
                "summary": "Autofix interrupted during discovery.",
                "steps": steps,
            }
        except Exception as exc:
            if apply_changes:
                previous = os.environ.get("HWDISCOVER_SKIP_NETWORK_BENCHMARK")
                os.environ["HWDISCOVER_SKIP_NETWORK_BENCHMARK"] = "1"
                try:
                    self.discover()
                    _record_step(
                        "discover-fallback",
                        True,
                        "Discovery recovered by skipping the network benchmark for this process.",
                    )
                except Exception as retry_exc:  # pragma: no cover - runtime safety path
                    _record_step(
                        "discover-fallback",
                        False,
                        f"Fallback discovery failed: {type(retry_exc).__name__}: {retry_exc}",
                    )
                finally:
                    if previous is None:
                        os.environ.pop("HWDISCOVER_SKIP_NETWORK_BENCHMARK", None)
                    else:
                        os.environ["HWDISCOVER_SKIP_NETWORK_BENCHMARK"] = previous
            else:
                _record_step("discover", False, f"Discovery failed: {type(exc).__name__}: {exc}")

        try:
            self.generate_universal_launcher_policy(goal="productivity", mode="balanced", apply=False, dry_run=True)
            _record_step("launcher-smoke", True, "Launcher policy generation works.")
        except Exception as exc:  # pragma: no cover - runtime safety path
            _record_step("launcher-smoke", False, f"Launcher policy failed: {type(exc).__name__}: {exc}")

        try:
            self.generate_unified_security_policy(goal="productivity", mode="balanced", apply=False, dry_run=True)
            _record_step("security-smoke", True, "Security policy generation works.")
        except Exception as exc:  # pragma: no cover - runtime safety path
            _record_step("security-smoke", False, f"Security policy failed: {type(exc).__name__}: {exc}")

        failed = [step for step in steps if step["status"] != "ok"]
        if failed:
            summary = f"Autofix completed with {len(failed)} failing step(s)."
        else:
            summary = "Autofix completed successfully; key subsystems responded."
        return {
            "enabled": True,
            "applied": apply_changes,
            "summary": summary,
            "steps": steps,
        }

    def run_cpu_optimization_loop(self, mode: str = "performance", interval_seconds: float = 10.0, apply: bool = False, dry_run: bool = True) -> None:
        while not self._stop_event.is_set():
            self.discover()
            self.generate_cpu_optimization_policy(mode=mode, apply=apply, dry_run=dry_run)
            self._stop_event.wait(interval_seconds)

    def run_memory_management_loop(self, mode: str = "balanced", interval_seconds: float = 10.0, apply: bool = False, dry_run: bool = True) -> None:
        while not self._stop_event.is_set():
            self.discover()
            self.generate_memory_management_policy(mode=mode, apply=apply, dry_run=dry_run)
            self._stop_event.wait(interval_seconds)

    def run_application_compatibility_loop(
        self,
        goal: str = "productivity",
        mode: str = "balanced",
        interval_seconds: float = 10.0,
        apply: bool = False,
        dry_run: bool = True,
    ) -> None:
        while not self._stop_event.is_set():
            self.discover()
            self.generate_application_compatibility_policy(goal=goal, mode=mode, apply=apply, dry_run=dry_run)
            self._stop_event.wait(interval_seconds)

    def run_unified_resource_loop(
        self,
        goal: str = "productivity",
        mode: str = "balanced",
        interval_seconds: float = 10.0,
        apply: bool = False,
        dry_run: bool = True,
    ) -> None:
        while not self._stop_event.is_set():
            self.discover()
            self.generate_unified_resource_policy(goal=goal, mode=mode, apply=apply, dry_run=dry_run)
            self._stop_event.wait(interval_seconds)

    def run_universal_launcher_loop(
        self,
        goal: str = "productivity",
        mode: str = "balanced",
        query: str = "",
        category: str = "",
        platform: str = "",
        limit: int = 30,
        interval_seconds: float = 10.0,
        apply: bool = False,
        dry_run: bool = True,
    ) -> None:
        while not self._stop_event.is_set():
            self.discover()
            self.generate_universal_launcher_policy(
                goal=goal,
                mode=mode,
                query=query,
                category=category,
                platform=platform,
                limit=limit,
                apply=apply,
                dry_run=dry_run,
            )
            self._stop_event.wait(interval_seconds)

    def run_unified_security_loop(
        self,
        goal: str = "productivity",
        mode: str = "balanced",
        interval_seconds: float = 10.0,
        apply: bool = False,
        dry_run: bool = True,
    ) -> None:
        while not self._stop_event.is_set():
            self.discover()
            self.generate_unified_security_policy(goal=goal, mode=mode, apply=apply, dry_run=dry_run)
            self._stop_event.wait(interval_seconds)

    def generate_bootloader_config(self) -> dict[str, Any]:
        snapshot = self.latest_snapshot or self.discover()
        payload = BootloaderConfigService(snapshot).generate()
        self.database.append_history(
            "bootloader_config",
            {
                "architecture": payload.get("architecture"),
                "firmware": payload.get("firmware"),
                "entries": [entry.get("profile") for entry in payload.get("entries", [])],
            },
        )
        return payload

    def generate_secure_boot_policy(self) -> dict[str, Any]:
        snapshot = self.latest_snapshot or self.discover()
        payload = SecureBootService(snapshot).generate()
        self.database.append_history(
            "secure_boot_policy",
            {
                "architecture": payload.get("architecture"),
                "enforcement_level": payload.get("enforcement_level"),
                "measured_boot": payload.get("measured_boot"),
                "runtime_integrity": payload.get("runtime_integrity"),
                "keys": [item.get("name") for item in payload.get("keys", [])],
            },
        )
        return payload

    def generate_input_control_policy(self, mode: str = "focus", apply: bool = False, dry_run: bool = True) -> dict[str, Any]:
        snapshot = self.latest_snapshot or self.discover()
        self.input_controller.apply_changes = apply
        self.input_controller.dry_run = dry_run
        decision = self.input_controller.decide(snapshot, mode=mode)
        payload = decision.to_dict()
        self.database.append_history(
            "input_policy",
            {
                "mode": mode,
                "applied": payload["applied"],
                "dry_run": payload["dry_run"],
                "device_types": list(payload["detection_summary"].get("types", {}).keys()),
            },
        )
        return payload

    def generate_network_stack_policy(self, mode: str = "balanced", apply: bool = False, dry_run: bool = True) -> dict[str, Any]:
        snapshot = self.latest_snapshot or self.discover()
        self.network_controller.apply_changes = apply
        self.network_controller.dry_run = dry_run
        decision = self.network_controller.decide(snapshot, mode=mode)
        payload = decision.to_dict()
        self.database.append_history(
            "network_policy",
            {
                "mode": mode,
                "applied": payload["applied"],
                "dry_run": payload["dry_run"],
                "primary_interface": payload["policy"].get("primary_interface", {}).get("interface_name"),
                "acceleration": payload["policy"].get("acceleration", {}),
            },
        )
        return payload

    def run_network_stack_loop(self, mode: str = "balanced", interval_seconds: float = 10.0, apply: bool = False, dry_run: bool = True) -> None:
        while not self._stop_event.is_set():
            self.discover()
            self.generate_network_stack_policy(mode=mode, apply=apply, dry_run=dry_run)
            self._stop_event.wait(interval_seconds)

    def generate_time_policy(self, mode: str = "focus", apply: bool = False, dry_run: bool = True) -> dict[str, Any]:
        snapshot = self.latest_snapshot or self.discover()
        self.time_controller.apply_changes = apply
        self.time_controller.dry_run = dry_run
        decision = self.time_controller.decide(snapshot, mode=mode)
        payload = decision.to_dict()
        self.database.append_history(
            "time_policy",
            {
                "mode": mode,
                "applied": payload["applied"],
                "dry_run": payload["dry_run"],
                "timer": payload["policy"].get("selected_timer", {}).get("name"),
                "sources": payload["timer_summary"].get("available_sources", []),
            },
        )
        return payload

    def run_time_control_loop(self, mode: str = "focus", interval_seconds: float = 10.0, apply: bool = False, dry_run: bool = True) -> None:
        while not self._stop_event.is_set():
            self.discover()
            self.generate_time_policy(mode=mode, apply=apply, dry_run=dry_run)
            self._stop_event.wait(interval_seconds)

    def run_input_control_loop(self, mode: str = "focus", interval_seconds: float = 10.0, apply: bool = False, dry_run: bool = True) -> None:
        while not self._stop_event.is_set():
            self.discover()
            self.generate_input_control_policy(mode=mode, apply=apply, dry_run=dry_run)
            self._stop_event.wait(interval_seconds)

    def optimize(self, workload: str = "productivity", apply: bool = False) -> dict[str, Any]:
        snapshot = self.latest_snapshot or self.discover()
        result: OptimizationResult = self.optimizer.optimize(snapshot, workload=workload, apply=apply)
        payload = result.to_dict()
        self.database.append_history(
            "optimization_result",
            {
                "workload": workload,
                "applied": payload["applied"],
                "blocked_by_safety": payload["blocked_by_safety"],
                "plan": payload["plan"],
            },
        )
        return payload

    def resource_rebalance(self, workload: str = "productivity", apply: bool = False, dry_run: bool = True) -> dict[str, Any]:
        snapshot = self.latest_snapshot or self.discover()
        self.resource_controller.apply_changes = apply
        self.resource_controller.dry_run = dry_run
        decision: ResourceDecision = self.resource_controller.decide(snapshot, workload=workload)
        payload = decision.to_dict()
        self.database.append_history(
            "resource_rebalance",
            {
                "workload": workload,
                "applied": payload["applied"],
                "dry_run": payload["dry_run"],
                "mode": payload["policy"]["mode"],
                "score": payload["policy"]["hardware_score"],
            },
        )
        return payload

    def run_resource_control_loop(
        self,
        workload: str = "productivity",
        interval_seconds: float = 10.0,
        apply: bool = False,
        dry_run: bool = True,
    ) -> None:
        while not self._stop_event.is_set():
            self.discover()
            self.resource_rebalance(workload=workload, apply=apply, dry_run=dry_run)
            self._stop_event.wait(interval_seconds)

    def monitor_once(self) -> dict[str, Any]:
        health = collect_health()
        sample = {
            "kind": "health",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "payload": health,
        }
        self.database.append_history("health", sample)
        return sample

    def _refresh_baselines(self, snapshot: HardwareSnapshot) -> None:
        for component, metric in snapshot.benchmarks.items():
            self.database.save_baseline(component, metric)

    def _derive_alerts(
        self,
        inventory: dict[str, Any],
        health: dict[str, Any],
        benchmarks: dict[str, Any],
    ) -> list[str]:
        alerts: list[str] = []
        cpu_count = int(inventory.get("cpu", {}).get("logical_cores") or 0)
        load_average = health.get("load_average", [0.0, 0.0, 0.0])
        max_temp = health.get("max_temperature_c")
        if cpu_count and load_average and load_average[0] > cpu_count * 1.5:
            alerts.append("High 1-minute load average relative to logical CPU count.")
        if isinstance(max_temp, (int, float)) and max_temp >= 85:
            alerts.append("Thermal headroom is low; sustained performance may degrade.")
        if not inventory.get("gpu", {}).get("adapters"):
            alerts.append("No GPU adapter detected; graphics workloads will be CPU-bound.")
        if benchmarks.get("storage", {}).get("scheduler_hint") == "none":
            alerts.append("NVMe storage detected; scheduler hint prefers none for latency.")
        return alerts

    def _build_optimization_profile(self, snapshot: dict[str, Any]) -> dict[str, Any]:
        inventory = snapshot.get("inventory", {})
        cpu = inventory.get("cpu", {})
        storage = inventory.get("storage", {})
        network = inventory.get("network", {})
        return {
            "name": "focus-oriented",
            "goal": "low_latency_productivity",
            "cpu": {
                "preempt": "full",
                "autogroup": False,
                "task_delay_acct": True,
                "isolated_candidate_count": max(int(cpu.get("logical_cores") or 0) - 1, 0),
            },
            "memory": {
                "prefer_numa_locality": True,
                "track_pressure": True,
            },
            "storage": {
                "scheduler": storage.get("scheduler_hint", "mq-deadline"),
                "writeback": "balanced",
            },
            "network": {
                "loopback_checked": network.get("loopback_present", True),
                "wireless_policy": "manual",
            },
            "monitoring": {
                "interval_seconds": 10,
                "record_thermal": True,
                "record_power": True,
            },
        }


def service_to_json(service: HardwareDiscoveryService) -> str:
    return json.dumps(service.export(), indent=2, sort_keys=True)
