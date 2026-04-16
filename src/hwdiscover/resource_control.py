from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from .database import HardwareDatabase


@dataclass(slots=True)
class ResourceSlice:
    name: str
    cpu_quota_percent: int
    cpu_weight: int
    memory_max_mb: int
    io_weight: int
    tasks_max: int
    gpu_tokens: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "cpu_quota_percent": self.cpu_quota_percent,
            "cpu_weight": self.cpu_weight,
            "memory_max_mb": self.memory_max_mb,
            "io_weight": self.io_weight,
            "tasks_max": self.tasks_max,
            "gpu_tokens": self.gpu_tokens,
        }


@dataclass(slots=True)
class ResourcePolicy:
    workload: str
    generated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    hardware_score: float = 0.0
    mode: str = "balanced"
    reasons: list[str] = field(default_factory=list)
    limits: dict[str, Any] = field(default_factory=dict)
    slices: list[ResourceSlice] = field(default_factory=list)
    predicted_behavior: dict[str, Any] = field(default_factory=dict)
    safety: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "workload": self.workload,
            "generated_at": self.generated_at,
            "hardware_score": self.hardware_score,
            "mode": self.mode,
            "reasons": self.reasons,
            "limits": self.limits,
            "slices": [slice_item.to_dict() for slice_item in self.slices],
            "predicted_behavior": self.predicted_behavior,
            "safety": self.safety,
        }


@dataclass(slots=True)
class ResourceAction:
    command: list[str]
    applied: bool
    output: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "command": self.command,
            "applied": self.applied,
            "output": self.output,
        }


@dataclass(slots=True)
class ResourceDecision:
    policy: ResourcePolicy
    applied: bool
    dry_run: bool
    actions: list[ResourceAction] = field(default_factory=list)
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


class SystemdResourceController:
    def __init__(self, database: HardwareDatabase, apply_changes: bool = False, dry_run: bool = True) -> None:
        self.database = database
        self.apply_changes = apply_changes
        self.dry_run = dry_run
        self._last_fingerprint: str | None = None

    def decide(self, snapshot: dict[str, Any], workload: str = "productivity") -> ResourceDecision:
        policy = self._build_policy(snapshot, workload)
        learning = self._learning_summary(workload)
        actions: list[ResourceAction] = []
        events: list[str] = []

        fingerprint = str(snapshot.get("fingerprint") or "")
        if self._last_fingerprint and fingerprint and fingerprint != self._last_fingerprint:
            events.append("hardware-change-detected")
            policy.reasons.append("fingerprint changed; forcing rebalance")
        if fingerprint:
            self._last_fingerprint = fingerprint

        applied = False
        if self.apply_changes:
            actions = self._apply_policy(policy)
            applied = any(action.applied for action in actions)
        decision = ResourceDecision(
            policy=policy,
            applied=applied,
            dry_run=self.dry_run,
            actions=actions,
            learning=learning,
            events=events,
        )
        self._persist(decision)
        return decision

    def _build_policy(self, snapshot: dict[str, Any], workload: str) -> ResourcePolicy:
        inventory = snapshot.get("inventory", {})
        health = snapshot.get("health", {})
        cpu = inventory.get("cpu", {})
        memory = inventory.get("memory", {})
        storage = inventory.get("storage", {})
        network = inventory.get("network", {})
        gpu = inventory.get("gpu", {})
        sensors = inventory.get("sensors", {})

        cores = max(int(cpu.get("logical_cores") or 1), 1)
        avg_freq = float(cpu.get("frequencies_mhz", {}).get("avg") or 1200.0)
        total_memory_mb = max(int(float(memory.get("total_mb") or 2048)), 512)
        storage_factor = self._storage_factor(storage)
        network_factor = self._network_factor(network)
        gpu_factor = self._gpu_factor(gpu)
        thermal_penalty = self._thermal_penalty(snapshot)
        power_penalty = self._power_penalty(sensors)

        hardware_score = (
            (cores * (avg_freq / 1000.0) * 8.0)
            + (total_memory_mb / 1024.0)
            + (storage_factor * 15.0)
            + (network_factor * 8.0)
            + (gpu_factor * 12.0)
        )
        adjustment = max(0.45, 1.0 - thermal_penalty - power_penalty)
        adjusted_score = round(hardware_score * adjustment, 2)

        mode = self._mode_for(workload, adjusted_score)
        limits = self._global_limits(cores, total_memory_mb, adjusted_score, mode)
        slices = self._slice_limits(cores, total_memory_mb, gpu_factor, storage_factor, mode)
        reasons = [
            f"workload={workload}",
            f"cores={cores}",
            f"avg_freq_mhz={round(avg_freq, 2)}",
            f"memory_mb={total_memory_mb}",
            f"thermal_penalty={round(thermal_penalty, 3)}",
            f"power_penalty={round(power_penalty, 3)}",
        ]
        predicted = self._predict_behavior(workload)
        safety = {
            "max_temperature_c": health.get("max_temperature_c"),
            "thermal_penalty": thermal_penalty,
            "power_penalty": power_penalty,
            "throttled": (thermal_penalty + power_penalty) >= 0.35,
        }
        return ResourcePolicy(
            workload=workload,
            hardware_score=adjusted_score,
            mode=mode,
            reasons=reasons,
            limits=limits,
            slices=slices,
            predicted_behavior=predicted,
            safety=safety,
        )

    def _global_limits(self, cores: int, memory_mb: int, score: float, mode: str) -> dict[str, Any]:
        cpu_quota = min(cores * 100, int(cores * 80 + score))
        mem_reserved = int(memory_mb * 0.15)
        mem_available = max(memory_mb - mem_reserved, 512)
        if mode == "battery":
            cpu_quota = int(cpu_quota * 0.6)
            mem_available = int(mem_available * 0.7)
        if mode == "compute":
            cpu_quota = min(cores * 100, int(cpu_quota * 1.1))
            mem_available = int(mem_available * 0.95)
        io_max = "1G" if score >= 120 else ("500M" if score >= 70 else "200M")
        return {
            "cpu_quota_percent": max(cpu_quota, 50),
            "memory_available_mb": max(mem_available, 512),
            "io_bandwidth_hint": io_max,
            "gpu_budget_hint": "high" if score >= 100 else ("balanced" if score >= 60 else "low"),
        }

    def _slice_limits(self, cores: int, memory_mb: int, gpu_factor: float, storage_factor: float, mode: str) -> list[ResourceSlice]:
        high_scale = 0.5
        balanced_scale = 0.3
        background_scale = 0.15
        if mode == "compute":
            high_scale = 0.62
            balanced_scale = 0.25
        elif mode == "battery":
            high_scale = 0.35
            balanced_scale = 0.3
            background_scale = 0.2

        high_cpu = max(100, int(cores * 100 * high_scale))
        balanced_cpu = max(50, int(cores * 100 * balanced_scale))
        background_cpu = max(25, int(cores * 100 * background_scale))
        io_weight_high = min(1000, max(100, int(600 + storage_factor * 200)))
        io_weight_balanced = min(900, max(100, int(450 + storage_factor * 120)))
        io_weight_bg = min(700, max(50, int(200 + storage_factor * 80)))
        gpu_tokens = max(0, int(gpu_factor * 100))

        return [
            ResourceSlice(
                name="hwdiscover-high.slice",
                cpu_quota_percent=high_cpu,
                cpu_weight=950,
                memory_max_mb=max(int(memory_mb * high_scale), 512),
                io_weight=io_weight_high,
                tasks_max=max(1024, cores * 512),
                gpu_tokens=max(50, gpu_tokens),
            ),
            ResourceSlice(
                name="hwdiscover-balanced.slice",
                cpu_quota_percent=balanced_cpu,
                cpu_weight=500,
                memory_max_mb=max(int(memory_mb * balanced_scale), 384),
                io_weight=io_weight_balanced,
                tasks_max=max(512, cores * 256),
                gpu_tokens=max(25, int(gpu_tokens * 0.6)),
            ),
            ResourceSlice(
                name="hwdiscover-background.slice",
                cpu_quota_percent=background_cpu,
                cpu_weight=100,
                memory_max_mb=max(int(memory_mb * background_scale), 256),
                io_weight=io_weight_bg,
                tasks_max=max(256, cores * 128),
                gpu_tokens=max(5, int(gpu_tokens * 0.2)),
            ),
        ]

    def _apply_policy(self, policy: ResourcePolicy) -> list[ResourceAction]:
        actions: list[ResourceAction] = []
        for slice_item in policy.slices:
            command = [
                "systemctl",
                "set-property",
                slice_item.name,
                f"CPUQuota={slice_item.cpu_quota_percent}%",
                f"CPUWeight={slice_item.cpu_weight}",
                f"MemoryMax={slice_item.memory_max_mb}M",
                f"IOWeight={slice_item.io_weight}",
                f"TasksMax={slice_item.tasks_max}",
            ]
            if self.dry_run:
                actions.append(ResourceAction(command=command, applied=False, output="dry-run"))
                continue
            try:
                completed = subprocess.run(command, check=False, capture_output=True, text=True, timeout=8.0)
                output = (completed.stdout or completed.stderr or "").strip()
                actions.append(ResourceAction(command=command, applied=(completed.returncode == 0), output=output))
            except (OSError, subprocess.TimeoutExpired) as error:
                actions.append(ResourceAction(command=command, applied=False, output=str(error)))
        return actions

    def _persist(self, decision: ResourceDecision) -> None:
        payload = decision.to_dict()
        self.database.save_optimization_profile(f"resource:{decision.policy.workload}", payload)
        self.database.append_history("resource_control", payload)

    def _learning_summary(self, workload: str) -> dict[str, Any]:
        rows = self.database.history(limit=120)
        related = [entry for entry in rows if entry.get("kind") == "resource_control"]
        matches = [entry for entry in related if entry.get("payload", {}).get("policy", {}).get("workload") == workload]
        thermal_samples: list[float] = []
        power_samples: list[float] = []
        for entry in matches:
            safety = entry.get("payload", {}).get("policy", {}).get("safety", {})
            thermal = safety.get("thermal_penalty")
            power = safety.get("power_penalty")
            if isinstance(thermal, (float, int)):
                thermal_samples.append(float(thermal))
            if isinstance(power, (float, int)):
                power_samples.append(float(power))
        average_thermal = round(sum(thermal_samples) / len(thermal_samples), 4) if thermal_samples else 0.0
        average_power = round(sum(power_samples) / len(power_samples), 4) if power_samples else 0.0
        return {
            "samples": len(matches),
            "average_thermal_penalty": average_thermal,
            "average_power_penalty": average_power,
            "recommended_stability_bias": round(max(0.1, min(0.9, 1.0 - average_thermal - average_power)), 3),
        }

    def _predict_behavior(self, workload: str) -> dict[str, Any]:
        rows = self.database.history(limit=60)
        related = [entry for entry in rows if entry.get("kind") == "resource_control"]
        if not related:
            return {
                "trend": "cold-start",
                "expected_mode": self._mode_for(workload, 70.0),
                "confidence": 0.35,
            }
        latest = related[0].get("payload", {}).get("policy", {})
        previous = related[1].get("payload", {}).get("policy", {}) if len(related) > 1 else {}
        latest_score = float(latest.get("hardware_score") or 0.0)
        previous_score = float(previous.get("hardware_score") or latest_score)
        trend = "stable"
        if latest_score - previous_score >= 5.0:
            trend = "improving"
        elif previous_score - latest_score >= 5.0:
            trend = "degrading"
        confidence = 0.55 if len(related) < 5 else 0.78
        return {
            "trend": trend,
            "expected_mode": latest.get("mode", "balanced"),
            "confidence": confidence,
            "based_on_samples": len(related),
        }

    def _mode_for(self, workload: str, score: float) -> str:
        normalized = (workload or "productivity").strip().lower()
        if normalized == "battery":
            return "battery"
        if normalized in {"compute", "gaming"}:
            return "compute" if score >= 70 else "balanced"
        if score < 40:
            return "safe"
        return "balanced"

    def _storage_factor(self, storage: dict[str, Any]) -> float:
        nvme = storage.get("nvme", [])
        if nvme:
            return 1.0
        controllers = storage.get("controllers", [])
        if any(str(item).lower() in {"sata", "ata"} for item in controllers):
            return 0.7
        if controllers:
            return 0.5
        return 0.35

    def _network_factor(self, network: dict[str, Any]) -> float:
        interfaces = network.get("interfaces", [])
        max_speed = 0.0
        for iface in interfaces:
            speed = iface.get("speed_mbps")
            try:
                max_speed = max(max_speed, float(speed))
            except (TypeError, ValueError):
                continue
        if max_speed >= 10000:
            return 1.0
        if max_speed >= 2500:
            return 0.8
        if max_speed >= 1000:
            return 0.65
        if max_speed > 0:
            return 0.45
        return 0.25

    def _gpu_factor(self, gpu: dict[str, Any]) -> float:
        adapters = gpu.get("adapters", [])
        if not adapters:
            return 0.0
        count = float(len(adapters))
        return min(1.2, 0.4 + count * 0.35)

    def _thermal_penalty(self, snapshot: dict[str, Any]) -> float:
        health = snapshot.get("health", {})
        max_temp = health.get("max_temperature_c")
        if not isinstance(max_temp, (float, int)):
            return 0.0
        value = float(max_temp)
        if value >= 95.0:
            return 0.5
        if value >= 90.0:
            return 0.35
        if value >= 85.0:
            return 0.2
        if value >= 75.0:
            return 0.1
        return 0.0

    def _power_penalty(self, sensors: dict[str, Any]) -> float:
        supplies = sensors.get("power_supplies", [])
        if not supplies:
            return 0.0
        penalty = 0.0
        for supply in supplies:
            supply_type = str(supply.get("type") or "").lower()
            status = str(supply.get("status") or "").lower()
            capacity = supply.get("capacity")
            if supply_type == "battery":
                penalty += 0.1
                if status == "discharging":
                    penalty += 0.12
                try:
                    cap = float(capacity)
                    if cap < 25:
                        penalty += 0.18
                except (TypeError, ValueError):
                    pass
        return min(0.45, penalty)


def policy_to_json(decision: ResourceDecision) -> str:
    return json.dumps(decision.to_dict(), indent=2, sort_keys=True)
