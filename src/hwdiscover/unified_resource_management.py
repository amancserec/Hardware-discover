from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from .application_compatibility import ApplicationCompatibilityEngine
from .database import HardwareDatabase


@dataclass(slots=True)
class UnifiedAppAllocation:
    app_id: str
    name: str
    platform: str
    category: str
    relevance: float
    distraction_risk: float
    priority_tier: str
    qos_class: str
    cpu_share_percent: float
    memory_target_mb: int
    io_weight: int
    gpu_share_percent: float
    dynamic_policy: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "app_id": self.app_id,
            "name": self.name,
            "platform": self.platform,
            "category": self.category,
            "relevance": self.relevance,
            "distraction_risk": self.distraction_risk,
            "priority_tier": self.priority_tier,
            "qos_class": self.qos_class,
            "cpu_share_percent": self.cpu_share_percent,
            "memory_target_mb": self.memory_target_mb,
            "io_weight": self.io_weight,
            "gpu_share_percent": self.gpu_share_percent,
            "dynamic_policy": self.dynamic_policy,
        }


@dataclass(slots=True)
class UnifiedResourceAction:
    name: str
    target: str
    strategy: str
    description: str
    command: list[str] | None = None
    applied: bool = False
    output: str = ""
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "target": self.target,
            "strategy": self.strategy,
            "description": self.description,
            "command": self.command,
            "applied": self.applied,
            "output": self.output,
            "details": self.details,
        }


@dataclass(slots=True)
class UnifiedResourcePolicy:
    goal: str
    mode: str
    generated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    policy_name: str = "unified-cross-platform-resource-management"
    unified_allocation: dict[str, Any] = field(default_factory=dict)
    goal_prioritization: dict[str, Any] = field(default_factory=dict)
    performance_monitoring: dict[str, Any] = field(default_factory=dict)
    integration: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    learning: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "goal": self.goal,
            "mode": self.mode,
            "generated_at": self.generated_at,
            "policy_name": self.policy_name,
            "unified_allocation": self.unified_allocation,
            "goal_prioritization": self.goal_prioritization,
            "performance_monitoring": self.performance_monitoring,
            "integration": self.integration,
            "warnings": self.warnings,
            "learning": self.learning,
            "text": self.to_text(),
        }

    def to_text(self) -> str:
        lines = [
            f"# Unified resource policy: {self.policy_name}",
            f"# goal={self.goal} mode={self.mode}",
            "",
            "[Unified allocation]",
        ]
        for key, value in self.unified_allocation.items():
            if key == "applications":
                continue
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Application allocations]")
        for item in self.unified_allocation.get("applications", []):
            lines.append(
                f"- {item.get('name')}: platform={item.get('platform')} tier={item.get('priority_tier')} qos={item.get('qos_class')} cpu={item.get('cpu_share_percent')}% mem={item.get('memory_target_mb')}MB io={item.get('io_weight')} gpu={item.get('gpu_share_percent')}%"
            )
        lines.append("")
        lines.append("[Goal prioritization]")
        for key, value in self.goal_prioritization.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Performance monitoring]")
        for key, value in self.performance_monitoring.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Integration]")
        for key, value in self.integration.items():
            lines.append(f"- {key}: {value}")
        if self.warnings:
            lines.append("")
            lines.append("[Warnings]")
            lines.extend(f"- {warning}" for warning in self.warnings)
        return "\n".join(lines).rstrip() + "\n"


@dataclass(slots=True)
class UnifiedResourceDecision:
    policy: UnifiedResourcePolicy
    applied: bool
    dry_run: bool
    actions: list[UnifiedResourceAction] = field(default_factory=list)
    learning: dict[str, Any] = field(default_factory=dict)
    events: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "policy": self.policy.to_dict(),
            "applied": self.applied,
            "dry_run": self.dry_run,
            "actions": [action.to_dict() for action in self.actions],
            "learning": self.learning,
            "events": self.events,
        }


class UnifiedResourceManagementEngine:
    def __init__(self, database: HardwareDatabase | None, apply_changes: bool = False, dry_run: bool = True) -> None:
        self.database = database
        self.apply_changes = apply_changes
        self.dry_run = dry_run

    @classmethod
    def generate_from_snapshot(cls, snapshot: dict[str, Any], goal: str = "productivity", mode: str = "balanced") -> UnifiedResourceDecision:
        return cls(database=None, apply_changes=False, dry_run=True).decide(snapshot, goal=goal, mode=mode)

    def decide(self, snapshot: dict[str, Any], goal: str = "productivity", mode: str = "balanced") -> UnifiedResourceDecision:
        inventory = snapshot.get("inventory", {})
        cpu = inventory.get("cpu", {})
        memory = inventory.get("memory", {})
        gpu = inventory.get("gpu", {})
        benchmarks = snapshot.get("benchmarks", {})
        health = snapshot.get("health", {})

        compatibility = ApplicationCompatibilityEngine(database=None, apply_changes=False, dry_run=True).decide(snapshot, goal=goal, mode=mode)
        app_profiles = compatibility.policy.application_profiles
        allocations = self._allocate(app_profiles, cpu, memory, gpu, health, goal, mode)
        monitoring = self._monitoring(allocations, benchmarks, health, memory, cpu, gpu)
        prioritization = self._prioritization(goal, mode, allocations, monitoring)
        integration = self._integration(goal, mode, allocations)
        warnings = self._warnings(allocations, monitoring)
        learning = self._learning(goal, mode)

        policy = UnifiedResourcePolicy(
            goal=goal,
            mode=mode,
            unified_allocation={
                "cpu_pool_percent": 100,
                "memory_pool_mb": max(512, int(float(memory.get("total_mb") or 2048) * 0.85)),
                "io_pool_weight": 1000,
                "gpu_pool_percent": 100 if gpu.get("adapters") else 0,
                "applications": [item.to_dict() for item in allocations],
            },
            goal_prioritization=prioritization,
            performance_monitoring=monitoring,
            integration=integration,
            warnings=warnings,
            learning=learning,
        )

        actions = self._actions(allocations, prioritization, monitoring)
        applied = False
        if self.apply_changes:
            actions = self._apply(actions)
            applied = any(action.applied for action in actions)

        events = self._events(monitoring, prioritization)
        decision = UnifiedResourceDecision(
            policy=policy,
            applied=applied,
            dry_run=self.dry_run,
            actions=actions,
            learning=learning,
            events=events,
        )
        self._persist(decision)
        return decision

    def _allocate(
        self,
        profiles: list[Any],
        cpu: dict[str, Any],
        memory: dict[str, Any],
        gpu: dict[str, Any],
        health: dict[str, Any],
        goal: str,
        mode: str,
    ) -> list[UnifiedAppAllocation]:
        if not profiles:
            return []
        logical_cores = max(1, int(cpu.get("logical_cores") or 1))
        total_memory = max(1024, int(float(memory.get("total_mb") or 2048)))
        has_gpu = bool(gpu.get("adapters"))
        temp = health.get("max_temperature_c")
        thermal_factor = 0.85 if isinstance(temp, (int, float)) and temp >= 85 else 1.0

        weighted: list[tuple[Any, float]] = []
        for profile in profiles:
            platform_factor = 1.0
            if profile.platform == "windows":
                platform_factor = 1.08
            elif profile.platform == "android":
                platform_factor = 0.95
            elif profile.platform == "web":
                platform_factor = 0.9
            relevance = float(profile.goal_relevance)
            distraction = float(profile.distraction_risk)
            score = max(0.05, (relevance * (1.0 - distraction * 0.5) * platform_factor))
            if mode == "performance":
                score *= 1.08
            if goal in {"focus", "study"} and distraction >= 0.6:
                score *= 0.6
            weighted.append((profile, score))

        total_score = sum(score for _, score in weighted) or 1.0
        allocations: list[UnifiedAppAllocation] = []
        for profile, score in weighted:
            share = score / total_score
            cpu_share = round(max(2.0, min(60.0, share * 100.0 * thermal_factor)), 2)
            mem_target = max(256, int(total_memory * share * 0.65))
            io_weight = max(50, min(1000, int(1000 * share * 1.4)))
            gpu_share = 0.0
            if has_gpu:
                gpu_bias = 1.0 if profile.platform in {"windows", "android"} else 0.85 if profile.platform == "web" else 0.9
                gpu_share = round(max(0.0, min(65.0, share * 100.0 * gpu_bias)), 2)

            if profile.goal_relevance >= 0.75 and profile.distraction_risk < 0.6:
                tier = "high"
                qos = "latency-critical"
            elif profile.goal_relevance >= 0.45:
                tier = "balanced"
                qos = "guaranteed"
            else:
                tier = "background"
                qos = "best-effort"

            allocations.append(
                UnifiedAppAllocation(
                    app_id=profile.app_id,
                    name=profile.name,
                    platform=profile.platform,
                    category=profile.category,
                    relevance=round(float(profile.goal_relevance), 3),
                    distraction_risk=round(float(profile.distraction_risk), 3),
                    priority_tier=tier,
                    qos_class=qos,
                    cpu_share_percent=cpu_share,
                    memory_target_mb=mem_target,
                    io_weight=io_weight,
                    gpu_share_percent=gpu_share,
                    dynamic_policy={
                        "reallocate_on_pressure": True,
                        "reallocate_on_goal_shift": True,
                        "cross_platform_slice": f"hwdiscover-{profile.platform}.slice",
                        "cores_hint": max(1, int(logical_cores * share)),
                    },
                )
            )
        return allocations

    def _monitoring(
        self,
        allocations: list[UnifiedAppAllocation],
        benchmarks: dict[str, Any],
        health: dict[str, Any],
        memory: dict[str, Any],
        cpu: dict[str, Any],
        gpu: dict[str, Any],
    ) -> dict[str, Any]:
        by_platform: dict[str, dict[str, float]] = {}
        for item in allocations:
            row = by_platform.setdefault(item.platform, {"cpu": 0.0, "memory": 0.0, "io": 0.0, "gpu": 0.0, "count": 0.0})
            row["cpu"] += item.cpu_share_percent
            row["memory"] += float(item.memory_target_mb)
            row["io"] += float(item.io_weight)
            row["gpu"] += item.gpu_share_percent
            row["count"] += 1.0

        pressure = health.get("pressure", {})
        memory_total = float(memory.get("total_mb") or 0.0)
        memory_available = float(memory.get("available_mb") or 0.0)
        memory_pressure = round(max(0.0, min(1.0, 1.0 - (memory_available / memory_total))) if memory_total > 0 else 0.0, 3)
        cpu_load_1m = float((health.get("load_average") or [0.0])[0] or 0.0)
        cpu_capacity = float(cpu.get("logical_cores") or 1.0)
        cpu_saturation = round(min(2.0, cpu_load_1m / max(1.0, cpu_capacity)), 3)

        io_hint = benchmarks.get("storage", {}).get("bandwidth_mb_s") or benchmarks.get("storage", {}).get("sequential_read_mb_s")
        net_hint = benchmarks.get("network", {}).get("throughput_mbps") or benchmarks.get("network", {}).get("loopback_throughput_mbps")

        bottlenecks: list[str] = []
        if memory_pressure >= 0.78:
            bottlenecks.append("memory-pressure")
        if cpu_saturation >= 1.1:
            bottlenecks.append("cpu-saturation")
        if isinstance(health.get("max_temperature_c"), (int, float)) and float(health.get("max_temperature_c")) >= 85:
            bottlenecks.append("thermal-throttling-risk")
        if not gpu.get("adapters") and any(item.platform in {"windows", "android"} for item in allocations):
            bottlenecks.append("gpu-acceleration-missing")

        suggestions: list[str] = []
        if "memory-pressure" in bottlenecks:
            suggestions.append("Reduce background app memory targets and increase shared cache reuse across runtimes.")
        if "cpu-saturation" in bottlenecks:
            suggestions.append("Promote high-relevance apps to latency-critical QoS and downgrade background slices.")
        if "thermal-throttling-risk" in bottlenecks:
            suggestions.append("Apply thermal-aware CPU caps and shift GPU-heavy tasks to shorter bursts.")
        if "gpu-acceleration-missing" in bottlenecks:
            suggestions.append("Prefer software fallback profile for cross-platform graphics and lower GPU budgets.")
        if not suggestions:
            suggestions.append("Current mixed-runtime resource policy is stable; continue adaptive monitoring.")

        return {
            "cross_platform_metrics": {
                "by_platform": by_platform,
                "cpu_saturation": cpu_saturation,
                "memory_pressure": memory_pressure,
                "io_bandwidth_hint_mb_s": io_hint,
                "network_throughput_hint_mbps": net_hint,
                "thermal_max_c": health.get("max_temperature_c"),
            },
            "resource_usage_correlation": {
                "cpu_vs_memory_pressure": round(cpu_saturation * memory_pressure, 3),
                "pressure_signals": pressure,
                "platform_allocation_skew": self._platform_skew(by_platform),
            },
            "bottlenecks": bottlenecks,
            "optimization_suggestions": suggestions,
        }

    def _prioritization(
        self,
        goal: str,
        mode: str,
        allocations: list[UnifiedAppAllocation],
        monitoring: dict[str, Any],
    ) -> dict[str, Any]:
        relevance_scores = {item.name: item.relevance for item in allocations}
        priorities = {
            item.name: {
                "tier": item.priority_tier,
                "qos": item.qos_class,
                "dynamic_reallocation": item.dynamic_policy,
            }
            for item in allocations
        }
        return {
            "goal": goal,
            "mode": mode,
            "application_relevance_scoring": relevance_scores,
            "dynamic_resource_reallocation": {
                "enabled": True,
                "trigger_on_memory_pressure": True,
                "trigger_on_cpu_saturation": True,
                "trigger_on_goal_change": True,
            },
            "priority_based_scheduling": priorities,
            "qos_enforcement": {
                "latency-critical": "high cpu share + high io weight + stricter cgroup slice",
                "guaranteed": "balanced cpu share + moderate io weight",
                "best-effort": "throttled cpu share + reduced io weight",
            },
            "observed_bottlenecks": monitoring.get("bottlenecks", []),
        }

    def _integration(self, goal: str, mode: str, allocations: list[UnifiedAppAllocation]) -> dict[str, Any]:
        platforms = sorted({item.platform for item in allocations})
        return {
            "single_control_interface": {
                "cli": "hwdiscover unified-resource",
                "api_get": "/api/v1/unified-resource-policy",
                "api_post": "/api/v1/unified-resource-control",
            },
            "consistent_policy_enforcement": {
                "shared_goal": goal,
                "shared_mode": mode,
                "platforms": platforms,
                "enforcement_model": "unified-cgroup-and-qos-profile",
            },
            "unified_logging_reporting": {
                "history_kind": "unified_resource_policy",
                "report_format": ["text", "json", "yaml"],
                "cross_platform_reporting": True,
            },
            "automated_optimization": {
                "enabled": True,
                "rebalance_interval_seconds": 10,
                "auto_suggestion_generation": True,
            },
        }

    def _warnings(self, allocations: list[UnifiedAppAllocation], monitoring: dict[str, Any]) -> list[str]:
        warnings: list[str] = []
        if not allocations:
            warnings.append("No applications were available for unified allocation; fallback profile was generated.")
        if "memory-pressure" in monitoring.get("bottlenecks", []):
            warnings.append("Memory pressure is high; cross-platform sharing should prioritize active goal apps only.")
        if "cpu-saturation" in monitoring.get("bottlenecks", []):
            warnings.append("CPU saturation detected; latency-critical QoS classes should preempt background workloads.")
        if "gpu-acceleration-missing" in monitoring.get("bottlenecks", []):
            warnings.append("GPU sharing is limited because no GPU adapter was detected.")
        return warnings

    def _learning(self, goal: str, mode: str) -> dict[str, Any]:
        if self.database is None:
            return {
                "samples": 0,
                "predicted_goal": goal,
                "predicted_mode": mode,
                "stability_bias": 0.75,
            }
        history = self.database.history(limit=120)
        matches = [
            entry
            for entry in history
            if entry.get("kind") == "unified_resource_policy"
            and entry.get("payload", {}).get("policy", {}).get("goal") == goal
            and entry.get("payload", {}).get("policy", {}).get("mode") == mode
        ]
        stable = sum(1 for entry in matches if not entry.get("payload", {}).get("policy", {}).get("warnings"))
        return {
            "samples": len(matches),
            "stable_samples": stable,
            "predicted_goal": goal,
            "predicted_mode": mode,
            "stability_bias": round(min(0.98, 0.55 + (stable / max(1, len(matches))) * 0.35) if matches else 0.75, 3),
        }

    def _actions(
        self,
        allocations: list[UnifiedAppAllocation],
        prioritization: dict[str, Any],
        monitoring: dict[str, Any],
    ) -> list[UnifiedResourceAction]:
        actions: list[UnifiedResourceAction] = []
        platform_rows: dict[str, dict[str, float]] = {}
        for item in allocations:
            row = platform_rows.setdefault(item.platform, {"cpu": 0.0, "memory": 0.0, "io": 0.0})
            row["cpu"] += item.cpu_share_percent
            row["memory"] += float(item.memory_target_mb)
            row["io"] += float(item.io_weight)
        for platform, row in platform_rows.items():
            command = [
                "systemctl",
                "set-property",
                f"hwdiscover-{platform}.slice",
                f"CPUQuota={int(min(100, max(5, row['cpu'])))}%",
                f"MemoryMax={int(max(256, row['memory']))}M",
                f"IOWeight={int(min(1000, max(50, row['io'] / max(1.0, len(allocations)))))}",
            ]
            actions.append(
                UnifiedResourceAction(
                    name="apply_platform_slice",
                    target=platform,
                    strategy="unified-allocation",
                    description=f"Apply unified resource slice limits for {platform} workloads.",
                    command=command,
                    details={"platform_allocation": row},
                )
            )

        actions.append(
            UnifiedResourceAction(
                name="enforce_qos",
                target="mixed-workloads",
                strategy="priority-scheduling",
                description="Enforce QoS classes and tiered scheduling across Linux/Windows/Android/web workloads.",
                details={"qos": prioritization.get("qos_enforcement", {})},
            )
        )
        actions.append(
            UnifiedResourceAction(
                name="emit_monitoring_report",
                target="unified-monitoring",
                strategy="performance-observability",
                description="Emit unified monitoring, bottleneck analysis, and optimization suggestions.",
                details={"monitoring": monitoring},
            )
        )
        return actions

    def _apply(self, actions: list[UnifiedResourceAction]) -> list[UnifiedResourceAction]:
        for action in actions:
            if self.dry_run:
                action.applied = False
                action.output = "dry-run"
                continue
            if not action.command:
                action.applied = False
                action.output = "advisory"
                continue
            try:
                completed = subprocess.run(action.command, check=False, capture_output=True, text=True, timeout=8.0)
                action.applied = completed.returncode == 0
                action.output = (completed.stdout or completed.stderr or "").strip()
            except (OSError, subprocess.TimeoutExpired) as error:
                action.applied = False
                action.output = str(error)
        return actions

    def _events(self, monitoring: dict[str, Any], prioritization: dict[str, Any]) -> list[str]:
        events: list[str] = []
        if monitoring.get("bottlenecks"):
            events.append("bottleneck-detected")
        if prioritization.get("dynamic_resource_reallocation", {}).get("enabled"):
            events.append("dynamic-reallocation-enabled")
        return events

    def _persist(self, decision: UnifiedResourceDecision) -> None:
        if self.database is None:
            return
        payload = decision.to_dict()
        self.database.save_optimization_profile(f"unified-resource:{decision.policy.goal}:{decision.policy.mode}", payload)
        self.database.append_history("unified_resource_policy", payload)

    def _platform_skew(self, by_platform: dict[str, dict[str, float]]) -> dict[str, float]:
        if not by_platform:
            return {}
        total_cpu = sum(row.get("cpu", 0.0) for row in by_platform.values()) or 1.0
        return {platform: round(row.get("cpu", 0.0) / total_cpu, 3) for platform, row in by_platform.items()}


def generate_unified_resource_policy(snapshot: dict[str, Any], goal: str = "productivity", mode: str = "balanced") -> dict[str, Any]:
    return UnifiedResourceManagementEngine.generate_from_snapshot(snapshot, goal=goal, mode=mode).to_dict()


def policy_to_json(decision: UnifiedResourceDecision) -> str:
    return json.dumps(decision.to_dict(), indent=2, sort_keys=True)
