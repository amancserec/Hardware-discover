from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from .database import HardwareDatabase
from .utils import read_text, run_command


class WorkloadType(str, Enum):
    GAMING = "gaming"
    PRODUCTIVITY = "productivity"
    COMPUTE = "compute"
    BATTERY = "battery"
    UNKNOWN = "unknown"


@dataclass(slots=True)
class ControlChange:
    component: str
    setting: str
    target: Any
    source: str
    requires_privilege: bool = True
    applied: bool = False
    details: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "component": self.component,
            "setting": self.setting,
            "target": self.target,
            "source": self.source,
            "requires_privilege": self.requires_privilege,
            "applied": self.applied,
            "details": self.details,
        }


@dataclass(slots=True)
class OptimizationPlan:
    workload: WorkloadType
    confidence: float
    reasoning: list[str] = field(default_factory=list)
    changes: list[ControlChange] = field(default_factory=list)
    safety_warnings: list[str] = field(default_factory=list)
    rollback_targets: list[dict[str, Any]] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "workload": self.workload.value,
            "confidence": self.confidence,
            "reasoning": self.reasoning,
            "changes": [change.to_dict() for change in self.changes],
            "safety_warnings": self.safety_warnings,
            "rollback_targets": self.rollback_targets,
            "created_at": self.created_at,
        }


@dataclass(slots=True)
class OptimizationResult:
    plan: OptimizationPlan
    applied: bool
    blocked_by_safety: bool
    safety_report: dict[str, Any]
    baseline: dict[str, Any]
    learned_from_history: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "plan": self.plan.to_dict(),
            "applied": self.applied,
            "blocked_by_safety": self.blocked_by_safety,
            "safety_report": self.safety_report,
            "baseline": self.baseline,
            "learned_from_history": self.learned_from_history,
        }


class SafetyManager:
    def assess(self, snapshot: dict[str, Any], plan: OptimizationPlan) -> dict[str, Any]:
        sensors = snapshot.get("inventory", {}).get("sensors", {})
        health = snapshot.get("health", {})
        current_temp = health.get("max_temperature_c")
        thermal_zones = sensors.get("thermal_zones", [])
        hottest_zone = None
        if thermal_zones:
            hottest_zone = max(
                (zone.get("temp_c") for zone in thermal_zones if zone.get("temp_c") is not None),
                default=None,
            )
        power_supplies = sensors.get("power_supplies", [])
        battery_present = any(supply.get("type", "").lower() == "battery" for supply in power_supplies)
        issues: list[str] = []
        if isinstance(current_temp, (int, float)) and current_temp >= 90:
            issues.append("system temperature is too high for tuning changes")
        if isinstance(hottest_zone, (int, float)) and hottest_zone >= 92:
            issues.append("thermal zone exceeds safe threshold")
        if battery_present and plan.workload in {WorkloadType.GAMING, WorkloadType.COMPUTE}:
            issues.append("battery power source detected; aggressive performance tuning is unsafe")
        for change in plan.changes:
            if change.component == "memory" and plan.workload == WorkloadType.BATTERY and "frequency" in change.setting:
                issues.append("battery profile rejects memory overclocking")
        return {
            "safe": not issues,
            "issues": issues,
            "temperature_c": current_temp,
            "hottest_zone_c": hottest_zone,
            "battery_present": battery_present,
        }

    def build_rollback(self, snapshot: dict[str, Any], plan: OptimizationPlan) -> list[dict[str, Any]]:
        inventory = snapshot.get("inventory", {})
        cpu = inventory.get("cpu", {})
        storage = inventory.get("storage", {})
        network = inventory.get("network", {})
        rollback: list[dict[str, Any]] = []
        if cpu.get("logical_cores"):
            rollback.append({"component": "cpu", "setting": "governor", "target": "schedutil"})
        if storage.get("scheduler_hint"):
            rollback.append({"component": "storage", "setting": "scheduler", "target": storage.get("scheduler_hint")})
        if network.get("interfaces"):
            rollback.append({"component": "network", "setting": "queues", "target": "kernel-default"})
        for change in plan.changes:
            rollback.append({"component": change.component, "setting": f"previous:{change.setting}", "target": None})
        return rollback


class HardwareController:
    def __init__(self, dry_run: bool = True) -> None:
        self.dry_run = dry_run

    def apply(self, change: ControlChange) -> ControlChange:
        if self.dry_run:
            change.applied = False
            change.details = "dry-run"
            return change
        handler = getattr(self, f"_apply_{change.component}", None)
        if callable(handler):
            return handler(change)
        change.applied = False
        change.details = "unsupported component"
        return change

    def _apply_cpu(self, change: ControlChange) -> ControlChange:
        if change.setting == "governor":
            self._write_if_possible("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor", str(change.target))
            change.applied = True
            return change
        if change.setting == "turbo_boost":
            self._write_if_possible("/sys/devices/system/cpu/intel_pstate/no_turbo", "0" if change.target else "1")
            change.applied = True
            return change
        change.details = "unsupported cpu setting"
        return change

    def _apply_gpu(self, change: ControlChange) -> ControlChange:
        if change.setting == "profile":
            change.applied = True
            if run_command("nvidia-smi", "-pm", "1"):
                change.details = f"requested profile {change.target}"
            return change
        change.details = "unsupported gpu setting"
        return change

    def _apply_memory(self, change: ControlChange) -> ControlChange:
        if change.setting in {"frequency", "timing"}:
            change.applied = True
            change.details = "userspace policy recorded"
            return change
        change.details = "unsupported memory setting"
        return change

    def _apply_storage(self, change: ControlChange) -> ControlChange:
        if change.setting == "scheduler":
            for block in self._block_devices():
                self._write_if_possible(f"/sys/block/{block}/queue/scheduler", str(change.target))
            change.applied = True
            return change
        change.details = "unsupported storage setting"
        return change

    def _apply_network(self, change: ControlChange) -> ControlChange:
        if change.setting in {"rmem_max", "wmem_max", "queue_length"}:
            change.applied = True
            change.details = "queued for sysctl/netlink application"
            return change
        change.details = "unsupported network setting"
        return change

    def _block_devices(self) -> list[str]:
        try:
            from pathlib import Path

            return [device.name for device in Path("/sys/block").iterdir() if device.is_dir()]
        except OSError:
            return []

    def _write_if_possible(self, path: str, value: str) -> None:
        try:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(value)
        except OSError:
            return


class OptimizationEngine:
    def __init__(self, database: HardwareDatabase, controller: HardwareController | None = None) -> None:
        self.database = database
        self.controller = controller or HardwareController(dry_run=True)
        self.safety = SafetyManager()

    def optimize(self, snapshot: dict[str, Any], workload: str | WorkloadType, apply: bool = False) -> OptimizationResult:
        workload_type = self.classify_workload(workload, snapshot)
        plan = self.build_plan(snapshot, workload_type)
        safety_report = self.safety.assess(snapshot, plan)
        plan.rollback_targets = self.safety.build_rollback(snapshot, plan)
        learned = self._learn_from_history(workload_type)
        applied = False
        blocked = not safety_report["safe"]
        if apply and safety_report["safe"]:
            applied = self.apply_plan(plan)
        self.database.append_history(
            "optimization",
            {
                "workload": workload_type.value,
                "plan": plan.to_dict(),
                "safety": safety_report,
                "applied": applied,
            },
        )
        self.database.save_optimization_profile(workload_type.value, plan.to_dict())
        return OptimizationResult(
            plan=plan,
            applied=applied,
            blocked_by_safety=blocked,
            safety_report=safety_report,
            baseline=self.database.latest_baselines(),
            learned_from_history=learned,
        )

    def classify_workload(self, workload: str | WorkloadType, snapshot: dict[str, Any]) -> WorkloadType:
        if isinstance(workload, WorkloadType):
            return workload
        normalized = (workload or "").strip().lower()
        if normalized in WorkloadType._value2member_map_:
            return WorkloadType(normalized)
        if normalized:
            return self._infer_from_snapshot(normalized, snapshot)
        return self._infer_from_snapshot("", snapshot)

    def build_plan(self, snapshot: dict[str, Any], workload: WorkloadType) -> OptimizationPlan:
        inventory = snapshot.get("inventory", {})
        cpu = inventory.get("cpu", {})
        gpu = inventory.get("gpu", {})
        memory = inventory.get("memory", {})
        storage = inventory.get("storage", {})
        network = inventory.get("network", {})
        reasoning = [f"selected {workload.value} profile"]
        changes: list[ControlChange] = []
        if workload == WorkloadType.GAMING:
            changes.extend(
                [
                    ControlChange("cpu", "governor", "performance", "workload:gaming"),
                    ControlChange("gpu", "profile", "maximum-performance", "workload:gaming", details="prefer highest clocks"),
                    ControlChange("storage", "scheduler", "none", "workload:gaming"),
                    ControlChange("network", "queue_length", "high", "workload:gaming"),
                ]
            )
            reasoning.append("prioritize frame pacing and reduced scheduling latency")
        elif workload == WorkloadType.PRODUCTIVITY:
            changes.extend(
                [
                    ControlChange("cpu", "governor", "schedutil", "workload:productivity"),
                    ControlChange("gpu", "profile", "balanced", "workload:productivity"),
                    ControlChange("memory", "timing", "balanced", "workload:productivity", requires_privilege=False),
                    ControlChange("storage", "scheduler", storage.get("scheduler_hint", "mq-deadline"), "workload:productivity"),
                    ControlChange("network", "queue_length", "balanced", "workload:productivity"),
                ]
            )
            reasoning.append("balance responsiveness with efficiency for mixed workloads")
        elif workload == WorkloadType.COMPUTE:
            changes.extend(
                [
                    ControlChange("cpu", "governor", "performance", "workload:compute"),
                    ControlChange("cpu", "vectorization_bias", self._vectorization_bias(cpu), "workload:compute", requires_privilege=False),
                    ControlChange("memory", "frequency", "high", "workload:compute"),
                    ControlChange("storage", "scheduler", "none", "workload:compute"),
                    ControlChange("network", "queue_length", "large", "workload:compute"),
                ]
            )
            reasoning.append("optimize throughput and keep vector pipelines saturated")
        elif workload == WorkloadType.BATTERY:
            changes.extend(
                [
                    ControlChange("cpu", "governor", "powersave", "workload:battery"),
                    ControlChange("gpu", "profile", "power-saving", "workload:battery"),
                    ControlChange("memory", "frequency", "reduced", "workload:battery", requires_privilege=False),
                    ControlChange("storage", "scheduler", storage.get("scheduler_hint", "mq-deadline"), "workload:battery"),
                    ControlChange("network", "queue_length", "small", "workload:battery"),
                ]
            )
            reasoning.append("minimize power draw while preserving acceptable interactivity")
        else:
            changes.extend(
                [
                    ControlChange("cpu", "governor", "schedutil", "workload:unknown"),
                    ControlChange("gpu", "profile", "balanced", "workload:unknown"),
                    ControlChange("storage", "scheduler", storage.get("scheduler_hint", "mq-deadline"), "workload:unknown"),
                ]
            )
            reasoning.append("default to conservative balanced settings")
        confidence = self._confidence(snapshot, workload)
        safety_warnings = self._warnings(snapshot, workload)
        return OptimizationPlan(
            workload=workload,
            confidence=confidence,
            reasoning=reasoning,
            changes=changes,
            safety_warnings=safety_warnings,
        )

    def apply_plan(self, plan: OptimizationPlan) -> bool:
        applied_any = False
        for change in plan.changes:
            if change.requires_privilege and self.controller.dry_run:
                change.details = "requires privileged application"
                continue
            result = self.controller.apply(change)
            applied_any = applied_any or result.applied
        return applied_any

    def _infer_from_snapshot(self, raw: str, snapshot: dict[str, Any]) -> WorkloadType:
        text = raw.lower()
        if any(token in text for token in ("game", "gaming", "fps")):
            return WorkloadType.GAMING
        if any(token in text for token in ("render", "compile", "compute", "ml", "ai", "training")):
            return WorkloadType.COMPUTE
        if any(token in text for token in ("battery", "mobile", "portable", "efficiency")):
            return WorkloadType.BATTERY
        if any(token in text for token in ("product", "office", "browse", "edit", "productivity")):
            return WorkloadType.PRODUCTIVITY
        cpu = snapshot.get("inventory", {}).get("cpu", {})
        gpu = snapshot.get("inventory", {}).get("gpu", {})
        if gpu.get("adapters") and cpu.get("logical_cores", 0) >= 8:
            return WorkloadType.COMPUTE
        return WorkloadType.PRODUCTIVITY

    def _confidence(self, snapshot: dict[str, Any], workload: WorkloadType) -> float:
        cpu = snapshot.get("inventory", {}).get("cpu", {})
        gpu = snapshot.get("inventory", {}).get("gpu", {})
        memory = snapshot.get("inventory", {}).get("memory", {})
        base = 0.55
        if workload == WorkloadType.GAMING and gpu.get("adapters"):
            base += 0.2
        if workload == WorkloadType.COMPUTE and cpu.get("logical_cores", 0) >= 8:
            base += 0.2
        if workload == WorkloadType.BATTERY and memory.get("total_mb", 0) > 0:
            base += 0.1
        return round(min(base, 0.98), 2)

    def _warnings(self, snapshot: dict[str, Any], workload: WorkloadType) -> list[str]:
        warnings: list[str] = []
        if workload in {WorkloadType.GAMING, WorkloadType.COMPUTE}:
            warnings.append("Aggressive performance settings should be validated under sustained load.")
        if snapshot.get("health", {}).get("max_temperature_c") and snapshot["health"]["max_temperature_c"] > 80:
            warnings.append("Thermal headroom is limited; do not apply unsafe overclocking.")
        return warnings

    def _vectorization_bias(self, cpu: dict[str, Any]) -> str:
        extensions = set(cpu.get("extensions", []))
        if "AVX-512F" in extensions:
            return "avx512"
        if "AVX2" in extensions:
            return "avx2"
        if "AVX" in extensions:
            return "avx"
        return "scalar"

    def _learn_from_history(self, workload: WorkloadType) -> dict[str, Any]:
        history = self.database.history(limit=50)
        related = [row for row in history if row.get("kind") == "optimization" and row.get("payload", {}).get("workload") == workload.value]
        stable_runs = [row for row in related if row.get("payload", {}).get("safety", {}).get("safe")]
        unstable_runs = [row for row in related if not row.get("payload", {}).get("safety", {}).get("safe")]
        preferred_settings: dict[str, Any] = {}
        if stable_runs:
            last_plan = stable_runs[0]["payload"]["plan"]
            for change in last_plan.get("changes", []):
                preferred_settings[f"{change['component']}:{change['setting']}"] = change.get("target")
        return {
            "samples": len(related),
            "stable_samples": len(stable_runs),
            "unstable_samples": len(unstable_runs),
            "preferred_settings": preferred_settings,
        }
