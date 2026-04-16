from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import math
import shlex
import subprocess
from pathlib import Path
from typing import Any

from .database import HardwareDatabase
from .utils import command_exists, read_text


@dataclass(slots=True)
class CPUCoreProfile:
    cpu_id: str
    package_id: str
    core_id: str
    die_id: str
    numa_node: str
    capacity: int | None
    governor: str
    current_mhz: float | None
    max_mhz: float | None
    min_mhz: float | None
    performance_class: str
    active: bool
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "cpu_id": self.cpu_id,
            "package_id": self.package_id,
            "core_id": self.core_id,
            "die_id": self.die_id,
            "numa_node": self.numa_node,
            "capacity": self.capacity,
            "governor": self.governor,
            "current_mhz": self.current_mhz,
            "max_mhz": self.max_mhz,
            "min_mhz": self.min_mhz,
            "performance_class": self.performance_class,
            "active": self.active,
            "notes": self.notes,
        }


@dataclass(slots=True)
class CPUAction:
    name: str
    target: str
    strategy: str
    description: str
    command: str | None = None
    hardware_path: str | None = None
    applied: bool = False
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "target": self.target,
            "strategy": self.strategy,
            "description": self.description,
            "command": self.command,
            "hardware_path": self.hardware_path,
            "applied": self.applied,
            "details": self.details,
        }


@dataclass(slots=True)
class CPUPolicy:
    mode: str
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    policy_name: str = "hardware-optimized-cpu"
    architecture: dict[str, Any] = field(default_factory=dict)
    topology: dict[str, Any] = field(default_factory=dict)
    cores: list[CPUCoreProfile] = field(default_factory=list)
    performance_state: dict[str, Any] = field(default_factory=dict)
    tuning: dict[str, Any] = field(default_factory=dict)
    acceleration: dict[str, Any] = field(default_factory=dict)
    scheduling: dict[str, Any] = field(default_factory=dict)
    learning: dict[str, Any] = field(default_factory=dict)
    regression: dict[str, Any] = field(default_factory=dict)
    workload_characterization: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    adaptation: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "created_at": self.created_at,
            "policy_name": self.policy_name,
            "architecture": self.architecture,
            "topology": self.topology,
            "cores": [core.to_dict() for core in self.cores],
            "performance_state": self.performance_state,
            "tuning": self.tuning,
            "acceleration": self.acceleration,
            "scheduling": self.scheduling,
            "learning": self.learning,
            "regression": self.regression,
            "workload_characterization": self.workload_characterization,
            "warnings": self.warnings,
            "adaptation": self.adaptation,
            "text": self.to_text(),
        }

    def to_text(self) -> str:
        lines = [
            f"# CPU policy: {self.policy_name}",
            f"# mode={self.mode}",
            "",
            "[Architecture]",
        ]
        for key, value in self.architecture.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Topology]")
        for key, value in self.topology.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Cores]")
        for core in self.cores:
            lines.append(
                f"- cpu{core.cpu_id} pkg={core.package_id} die={core.die_id} class={core.performance_class} active={core.active} governor={core.governor}"
            )
        lines.append("")
        lines.append("[Performance state]")
        for key, value in self.performance_state.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Tuning]")
        for key, value in self.tuning.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Acceleration]")
        for key, value in self.acceleration.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Scheduling]")
        for key, value in self.scheduling.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Workload]")
        for key, value in self.workload_characterization.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Learning]")
        for key, value in self.learning.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Regression]")
        for key, value in self.regression.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Adaptation]")
        for key, value in self.adaptation.items():
            lines.append(f"- {key}: {value}")
        if self.warnings:
            lines.append("")
            lines.append("[Warnings]")
            lines.extend(f"- {warning}" for warning in self.warnings)
        return "\n".join(lines).rstrip() + "\n"


@dataclass(slots=True)
class CPUDecision:
    policy: CPUPolicy
    applied: bool
    dry_run: bool
    actions: list[CPUAction] = field(default_factory=list)
    learning: dict[str, Any] = field(default_factory=dict)
    cpu_summary: dict[str, Any] = field(default_factory=dict)
    events: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "policy": self.policy.to_dict(),
            "applied": self.applied,
            "dry_run": self.dry_run,
            "actions": [action.to_dict() for action in self.actions],
            "learning": self.learning,
            "cpu_summary": self.cpu_summary,
            "events": self.events,
        }


class CPUOptimizationEngine:
    def __init__(self, database: HardwareDatabase | None, apply_changes: bool = False, dry_run: bool = True) -> None:
        self.database = database
        self.apply_changes = apply_changes
        self.dry_run = dry_run
        self._last_fingerprint: str | None = None

    @classmethod
    def generate_from_snapshot(cls, snapshot: dict[str, Any], mode: str = "performance") -> CPUDecision:
        engine = cls(database=None, apply_changes=False, dry_run=True)
        return engine.decide(snapshot, mode=mode)

    def decide(self, snapshot: dict[str, Any], mode: str = "performance") -> CPUDecision:
        inventory = snapshot.get("inventory", {})
        cpu = inventory.get("cpu", {})
        memory = inventory.get("memory", {})
        health = snapshot.get("health", {})
        benchmarks = snapshot.get("benchmarks", {})
        battery_hint = self._battery_hint(snapshot)

        profiles = self._profile_cores(cpu, memory, mode)
        architecture = self._architecture_profile(cpu, memory)
        tuning = self._tuning_profile(cpu, memory, health, mode, profiles, battery_hint)
        acceleration = self._acceleration_profile(cpu, mode)
        scheduling = self._scheduling_profile(cpu, memory, mode, profiles)
        workload_characterization = self._workload_characterization(snapshot, mode)
        regression = self._regression_profile(snapshot, benchmarks)
        learning = self._learning_summary(mode, cpu, profiles, tuning)
        warnings = self._warnings(snapshot, profiles, tuning, regression)
        adaptation = self._adaptation_summary(cpu, memory, mode, tuning, scheduling)
        policy = CPUPolicy(
            mode=mode,
            architecture=architecture,
            topology=cpu.get("topology", {}),
            cores=profiles,
            performance_state=self._performance_state_summary(cpu, tuning),
            tuning=tuning,
            acceleration=acceleration,
            scheduling=scheduling,
            learning=learning,
            regression=regression,
            workload_characterization=workload_characterization,
            warnings=warnings,
            adaptation=adaptation,
        )
        actions = self._build_actions(policy, cpu, memory, profiles)
        events = self._events(snapshot, tuning, regression, architecture)

        fingerprint = str(snapshot.get("fingerprint") or "")
        if self._last_fingerprint and fingerprint and fingerprint != self._last_fingerprint:
            events.append("hardware-change-detected")
            policy.warnings.append("Hardware fingerprint changed; CPU policy was re-evaluated.")
        if fingerprint:
            self._last_fingerprint = fingerprint

        applied = False
        if self.apply_changes:
            actions = self._apply_actions(actions)
            applied = any(action.applied for action in actions)

        decision = CPUDecision(
            policy=policy,
            applied=applied,
            dry_run=self.dry_run,
            actions=actions,
            learning=learning,
            cpu_summary=self._cpu_summary(cpu, memory, profiles),
            events=events,
        )
        self._persist(decision)
        return decision

    def _profile_cores(self, cpu: dict[str, Any], memory: dict[str, Any], mode: str) -> list[CPUCoreProfile]:
        topology = cpu.get("topology", {}) or {}
        core_groups = topology.get("core_groups", []) or []
        capacities = [int(item) for item in topology.get("capacities", []) if str(item).isdigit()]
        max_capacity = max(capacities) if capacities else None
        min_capacity = min(capacities) if capacities else None
        big_little = bool(topology.get("big_little_hint", {}).get("heterogeneous"))
        profiles: list[CPUCoreProfile] = []
        for group in core_groups:
            cpu_id = str(group.get("cpu", "0"))
            capacity = self._as_int(group.get("capacity"))
            performance_class = self._performance_class(capacity, max_capacity, min_capacity, big_little)
            governor = str(group.get("policy") or self._current_governor(cpu) or "unknown")
            current_mhz = self._as_float(group.get("current_mhz"))
            max_mhz = self._as_float(group.get("max_mhz"))
            min_mhz = self._as_float(group.get("min_mhz"))
            active = self._is_core_active(cpu_id)
            notes = []
            if big_little:
                notes.append("Heterogeneous topology detected.")
            if performance_class == "performance":
                notes.append("High-capacity core candidate for latency-sensitive work.")
            if performance_class == "efficiency":
                notes.append("Efficiency core candidate for background or battery-sensitive work.")
            if mode == "battery" and performance_class == "performance":
                notes.append("Candidate for core parking under battery mode.")
            profiles.append(
                CPUCoreProfile(
                    cpu_id=cpu_id,
                    package_id=str(group.get("package_id") or "0"),
                    core_id=str(group.get("core_id") or cpu_id),
                    die_id=str(group.get("die_id") or group.get("package_id") or "0"),
                    numa_node=self._numa_node_for_cpu(cpu_id, memory),
                    capacity=capacity,
                    governor=governor,
                    current_mhz=current_mhz,
                    max_mhz=max_mhz,
                    min_mhz=min_mhz,
                    performance_class=performance_class,
                    active=active,
                    notes=notes,
                )
            )
        if not profiles:
            profiles.append(
                CPUCoreProfile(
                    cpu_id="0",
                    package_id="0",
                    core_id="0",
                    die_id="0",
                    numa_node="0",
                    capacity=None,
                    governor=self._current_governor(cpu) or "unknown",
                    current_mhz=self._as_float(cpu.get("frequencies_mhz", {}).get("avg")),
                    max_mhz=self._as_float(cpu.get("frequencies_mhz", {}).get("max")),
                    min_mhz=self._as_float(cpu.get("frequencies_mhz", {}).get("min")),
                    performance_class="balanced",
                    active=True,
                    notes=["CPU topology was not fully exposed; using a conservative single-profile fallback."],
                )
            )
        return profiles

    def _architecture_profile(self, cpu: dict[str, Any], memory: dict[str, Any]) -> dict[str, Any]:
        vendor = str(cpu.get("vendor") or "").lower()
        arch = str(cpu.get("architecture") or "generic").lower()
        extensions = cpu.get("extensions", []) or []
        topology = cpu.get("topology", {}) or {}
        memory_nodes = memory.get("numa_nodes", []) or []
        return {
            "architecture": arch,
            "vendor": vendor,
            "intel_profile": self._intel_profile(vendor, cpu),
            "amd_profile": self._amd_profile(vendor, cpu),
            "arm_profile": self._arm_profile(arch, cpu),
            "big_little": bool(topology.get("big_little_hint", {}).get("heterogeneous")),
            "numa_nodes": len(memory_nodes),
            "extensions": extensions,
            "vectorization_bias": self._vectorization_bias(cpu),
            "crypto_acceleration": self._crypto_acceleration(cpu),
            "specialized_instructions": self._specialized_instructions(cpu),
            "co_processor_offload": self._co_processor_offload(cpu),
        }

    def _tuning_profile(
        self,
        cpu: dict[str, Any],
        memory: dict[str, Any],
        health: dict[str, Any],
        mode: str,
        profiles: list[CPUCoreProfile],
        battery_hint: bool,
    ) -> dict[str, Any]:
        vendor = str(cpu.get("vendor") or "").lower()
        big_little = any(profile.performance_class == "efficiency" for profile in profiles) and any(profile.performance_class == "performance" for profile in profiles)
        performance_ratio = self._performance_ratio(cpu)
        thermal = health.get("max_temperature_c")
        on_battery = battery_hint
        governor = self._target_governor(vendor, mode, big_little, thermal, on_battery)
        epp = self._target_epp(mode, on_battery, thermal)
        boost = self._target_boost(mode, thermal)
        active_cores = self._target_active_cores(profiles, mode, thermal, on_battery)
        parked_cores = [profile.cpu_id for profile in profiles if profile.active and (self._to_int(profile.cpu_id) or 0) >= active_cores]
        numa_nodes = self._preferred_numa_nodes(cpu, memory, profiles, mode)
        return {
            "governor": governor,
            "epp": epp,
            "boost": boost,
            "performance_ratio": performance_ratio,
            "active_core_target": active_cores,
            "parked_cores": parked_cores,
            "preferred_numa_nodes": numa_nodes,
            "frequency_scaling": "dynamic" if governor == "schedutil" else "fixed" if governor == "performance" else "adaptive",
            "thermal_guard": isinstance(thermal, (int, float)) and thermal >= 80,
            "power_balance": "power" if on_battery else ("performance" if mode in {"performance", "compute", "gaming", "latency"} else "balanced"),
        }

    def _acceleration_profile(self, cpu: dict[str, Any], mode: str) -> dict[str, Any]:
        flags = set(cpu.get("flags", []))
        extensions = set(cpu.get("extensions", []))
        return {
            "auto_vectorization": self._vectorization_bias(cpu),
            "crypto_acceleration": self._crypto_acceleration(cpu),
            "specialized_instruction_utilization": self._specialized_instructions(cpu),
            "co_processor_offloading": self._co_processor_offload(cpu),
            "mode_bias": mode,
            "avx_available": any(name in extensions for name in ("AVX", "AVX2", "AVX-512F")),
            "sve_or_neon": any(flag in flags for flag in ("neon", "asimd", "sve", "sve2")),
            "rvv": any(flag in flags for flag in ("rvv", "v")),
        }

    def _scheduling_profile(self, cpu: dict[str, Any], memory: dict[str, Any], mode: str, profiles: list[CPUCoreProfile]) -> dict[str, Any]:
        numa_nodes = self._preferred_numa_nodes(cpu, memory, profiles, mode)
        big_little = any(profile.performance_class == "efficiency" for profile in profiles) and any(profile.performance_class == "performance" for profile in profiles)
        return {
            "numa_aware": len(numa_nodes) > 1,
            "preferred_numa_nodes": numa_nodes,
            "big_little_aware": big_little,
            "core_parking": self._core_parking_strategy(mode, profiles),
            "thermal_aware": True,
            "latency_mode": mode in {"latency", "gaming"},
        }

    def _workload_characterization(self, snapshot: dict[str, Any], mode: str) -> dict[str, Any]:
        cpu = snapshot.get("inventory", {}).get("cpu", {})
        benchmarks = snapshot.get("benchmarks", {}).get("cpu", {})
        load_average = snapshot.get("health", {}).get("load_average", [0.0, 0.0, 0.0])
        return {
            "mode": mode,
            "load_average": load_average,
            "cpu_benchmark_ops_per_second": benchmarks.get("ops_per_second"),
            "benchmark_name": benchmarks.get("benchmark"),
            "logical_cores": cpu.get("logical_cores"),
            "smt": cpu.get("features", {}).get("smt"),
            "vectorization_bias": self._vectorization_bias(cpu),
            "crypto_acceleration": self._crypto_acceleration(cpu),
        }

    def _regression_profile(self, snapshot: dict[str, Any], benchmarks: dict[str, Any]) -> dict[str, Any]:
        current = benchmarks.get("cpu", {}) or {}
        baseline = snapshot.get("baselines", {}).get("cpu", {}) or {}
        current_ops = self._as_float(current.get("ops_per_second"))
        baseline_ops = self._as_float(baseline.get("ops_per_second"))
        delta = None
        regression = False
        if current_ops is not None and baseline_ops not in {None, 0}:
            delta = round(((current_ops - baseline_ops) / baseline_ops) * 100.0, 2)
            regression = current_ops < baseline_ops * 0.9
        return {
            "current_ops_per_second": current_ops,
            "baseline_ops_per_second": baseline_ops,
            "delta_percent": delta,
            "regression_detected": regression,
            "note": "Current CPU benchmark is below baseline." if regression else "No CPU performance regression detected.",
        }

    def _performance_state_summary(self, cpu: dict[str, Any], tuning: dict[str, Any]) -> dict[str, Any]:
        states = cpu.get("performance_states", {}) or {}
        return {
            "available": states.get("available", False),
            "governor": tuning.get("governor"),
            "epp": tuning.get("epp"),
            "boost": tuning.get("boost"),
            "current_governors": states.get("current_governors", []),
            "boost_enabled": states.get("boost_enabled", ""),
        }

    def _build_actions(self, policy: CPUPolicy, cpu: dict[str, Any], memory: dict[str, Any], profiles: list[CPUCoreProfile]) -> list[CPUAction]:
        actions: list[CPUAction] = []
        governor_writes = self._governor_writes(policy.tuning.get("governor"), cpu)
        if governor_writes:
            actions.append(
                CPUAction(
                    name="set_governor",
                    target="cpufreq",
                    strategy="dynamic-frequency-scaling",
                    description="Apply the selected CPU governor across detected cpufreq policies.",
                    details={"writes": governor_writes, "value": policy.tuning.get("governor")},
                )
            )
        epp_writes = self._epp_writes(policy.tuning.get("epp"), cpu)
        if epp_writes:
            actions.append(
                CPUAction(
                    name="set_energy_preference",
                    target="cpufreq",
                    strategy="power-performance-balance",
                    description="Set energy performance preference to match workload and power state.",
                    details={"writes": epp_writes, "value": policy.tuning.get("epp")},
                )
            )
        boost_write = self._boost_write(policy.tuning.get("boost"))
        if boost_write:
            actions.append(
                CPUAction(
                    name="set_boost",
                    target="cpufreq",
                    strategy="performance-state-management",
                    description="Enable or disable CPU boost behavior for the current workload.",
                    hardware_path=boost_write["path"],
                    details={"writes": [boost_write], "value": policy.tuning.get("boost")},
                )
            )
        parking_writes = self._parking_writes(policy.scheduling.get("core_parking", {}))
        if parking_writes:
            actions.append(
                CPUAction(
                    name="core_parking",
                    target="cpu-online",
                    strategy="core-parking",
                    description="Park or activate cores according to the current performance and thermal profile.",
                    details={"writes": parking_writes, "parked": policy.tuning.get("parked_cores", [])},
                )
            )
        minmax_writes = self._frequency_bound_writes(cpu, policy)
        if minmax_writes:
            actions.append(
                CPUAction(
                    name="frequency_bounds",
                    target="cpufreq",
                    strategy="frequency-scaling-bounds",
                    description="Bias min/max frequency limits toward the selected hardware profile.",
                    details={"writes": minmax_writes},
                )
            )
        if not actions:
            actions.append(
                CPUAction(
                    name="advisory_only",
                    target="system",
                    strategy="software-fallback",
                    description="No writable CPU control surface was detected; retain advisory tuning only.",
                    details={"hotplug_ready": True},
                )
            )
        return actions

    def _apply_actions(self, actions: list[CPUAction]) -> list[CPUAction]:
        for action in actions:
            if self.dry_run:
                action.applied = False
                action.details["result"] = "dry-run"
                continue
            writes = action.details.get("writes") or []
            if writes and self._apply_writes(writes):
                action.applied = True
                action.details["result"] = "sysfs-write"
                continue
            if action.command and self._run_command(action.command):
                action.applied = True
                action.details["result"] = "command-executed"
                continue
            action.applied = False
            action.details["result"] = "unapplied"
        return actions

    def _persist(self, decision: CPUDecision) -> None:
        if self.database is None:
            return
        payload = decision.to_dict()
        self.database.save_optimization_profile(f"cpu:{decision.policy.mode}", payload)
        self.database.append_history("cpu_policy", payload)

    def _learning_summary(self, mode: str, cpu: dict[str, Any], profiles: list[CPUCoreProfile], tuning: dict[str, Any]) -> dict[str, Any]:
        if self.database is None:
            return {
                "samples": 0,
                "predicted_governor": tuning.get("governor"),
                "predicted_epp": tuning.get("epp"),
                "stability_bias": 0.75,
            }
        history = self.database.history(limit=120)
        related = [entry for entry in history if entry.get("kind") == "cpu_policy"]
        matching = [entry for entry in related if entry.get("payload", {}).get("policy", {}).get("mode") == mode]
        governor_counts: dict[str, int] = {}
        epp_counts: dict[str, int] = {}
        stable_samples = 0
        for entry in matching:
            policy = entry.get("payload", {}).get("policy", {})
            governor = policy.get("tuning", {}).get("governor")
            epp = policy.get("tuning", {}).get("epp")
            regression = policy.get("regression", {}).get("regression_detected")
            if governor:
                governor_counts[governor] = governor_counts.get(governor, 0) + 1
            if epp:
                epp_counts[epp] = epp_counts.get(epp, 0) + 1
            if not regression:
                stable_samples += 1
        predicted_governor = max(governor_counts, key=governor_counts.get) if governor_counts else tuning.get("governor")
        predicted_epp = max(epp_counts, key=epp_counts.get) if epp_counts else tuning.get("epp")
        stability_bias = 0.75 if not matching else round(min(0.98, 0.55 + (stable_samples / max(1, len(matching))) * 0.35), 3)
        return {
            "samples": len(matching),
            "stable_samples": stable_samples,
            "predicted_governor": predicted_governor,
            "predicted_epp": predicted_epp,
            "governor_counts": governor_counts,
            "epp_counts": epp_counts,
            "stability_bias": stability_bias,
        }

    def _warnings(self, snapshot: dict[str, Any], profiles: list[CPUCoreProfile], tuning: dict[str, Any], regression: dict[str, Any]) -> list[str]:
        warnings: list[str] = []
        health = snapshot.get("health", {})
        thermal = health.get("max_temperature_c")
        if not profiles:
            warnings.append("CPU topology was not fully detected; tuning falls back to conservative defaults.")
        if isinstance(thermal, (int, float)) and thermal >= 85:
            warnings.append("Thermal headroom is low; aggressive boosting or parking changes should be validated.")
        if regression.get("regression_detected"):
            warnings.append("Current CPU benchmark regressed against the saved baseline.")
        if tuning.get("thermal_guard"):
            warnings.append("Thermal guard is active and may reduce maximum boost behavior.")
        if snapshot.get("inventory", {}).get("cpu", {}).get("topology", {}).get("big_little_hint", {}).get("heterogeneous"):
            warnings.append("Heterogeneous big.LITTLE topology detected; pinning decisions should remain workload-aware.")
        return warnings

    def _adaptation_summary(self, cpu: dict[str, Any], memory: dict[str, Any], mode: str, tuning: dict[str, Any], scheduling: dict[str, Any]) -> dict[str, Any]:
        return {
            "mode": mode,
            "architecture": cpu.get("architecture"),
            "vendor": cpu.get("vendor"),
            "numa_nodes": len(memory.get("numa_nodes", []) or []),
            "big_little": cpu.get("topology", {}).get("big_little_hint", {}).get("heterogeneous", False),
            "governor": tuning.get("governor"),
            "epp": tuning.get("epp"),
            "active_core_target": tuning.get("active_core_target"),
            "preferred_numa_nodes": scheduling.get("preferred_numa_nodes", []),
        }

    def _events(self, snapshot: dict[str, Any], tuning: dict[str, Any], regression: dict[str, Any], architecture: dict[str, Any]) -> list[str]:
        events: list[str] = []
        if tuning.get("boost") == "on":
            events.append("boost-enabled")
        if tuning.get("thermal_guard"):
            events.append("thermal-guard-active")
        if architecture.get("vectorization_bias") in {"avx512", "avx2", "avx", "sve", "rvv"}:
            events.append("vectorization-optimized")
        if architecture.get("crypto_acceleration"):
            events.append("crypto-accelerated")
        if regression.get("regression_detected"):
            events.append("cpu-regression-detected")
        if snapshot.get("inventory", {}).get("cpu", {}).get("topology", {}).get("big_little_hint", {}).get("heterogeneous"):
            events.append("heterogeneous-topology")
        return events

    def _cpu_summary(self, cpu: dict[str, Any], memory: dict[str, Any], profiles: list[CPUCoreProfile]) -> dict[str, Any]:
        active = sum(1 for profile in profiles if profile.active)
        return {
            "logical_cores": cpu.get("logical_cores"),
            "active_cores": active,
            "parkable_cores": max(len(profiles) - active, 0),
            "numa_nodes": len(memory.get("numa_nodes", []) or []),
            "extensions": cpu.get("extensions", []),
            "big_little": cpu.get("topology", {}).get("big_little_hint", {}).get("heterogeneous", False),
        }

    def _intel_profile(self, vendor: str, cpu: dict[str, Any]) -> dict[str, Any]:
        flags = set(cpu.get("flags", []))
        return {
            "detected": "intel" in vendor or "genuineintel" in vendor,
            "pstate_driver": "intel_pstate" if "intel" in vendor or "genuineintel" in vendor else "generic",
            "preferred_governor": "performance" if flags & {"avx2", "avx512f"} else "schedutil",
            "preferred_epp": "performance",
            "microcode_hint": "intel-microcode" if "intel" in vendor or "genuineintel" in vendor else None,
        }

    def _amd_profile(self, vendor: str, cpu: dict[str, Any]) -> dict[str, Any]:
        flags = set(cpu.get("flags", []))
        return {
            "detected": "amd" in vendor or "authenticamd" in vendor,
            "pstate_driver": "amd_pstate" if "amd" in vendor or "authenticamd" in vendor else "generic",
            "preferred_governor": "performance" if flags & {"avx2", "fma"} else "schedutil",
            "preferred_epp": "balance_performance",
            "microcode_hint": "amd-ucode" if "amd" in vendor or "authenticamd" in vendor else None,
        }

    def _arm_profile(self, arch: str, cpu: dict[str, Any]) -> dict[str, Any]:
        flags = set(cpu.get("flags", []))
        return {
            "detected": arch.startswith("arm"),
            "preferred_governor": "schedutil",
            "preferred_epp": "balance_performance" if flags & {"sve", "sve2"} else "balance_power",
            "big_little_supported": bool(cpu.get("topology", {}).get("big_little_hint", {}).get("heterogeneous")),
        }

    def _vectorization_bias(self, cpu: dict[str, Any]) -> str:
        extensions = set(cpu.get("extensions", []))
        flags = set(cpu.get("flags", []))
        if "AVX-512F" in extensions:
            return "avx512"
        if "AVX2" in extensions:
            return "avx2"
        if "AVX" in extensions:
            return "avx"
        if any(flag in flags for flag in ("sve2", "sve")):
            return "sve"
        if any(flag in flags for flag in ("rvv", "v")):
            return "rvv"
        if any(flag in flags for flag in ("neon", "asimd")):
            return "neon"
        return "scalar"

    def _crypto_acceleration(self, cpu: dict[str, Any]) -> bool:
        features = cpu.get("security_features", {}) or {}
        flags = set(cpu.get("flags", []))
        return bool(features.get("aes_acceleration") or features.get("arm_crypto") or "sha_ni" in flags)

    def _specialized_instructions(self, cpu: dict[str, Any]) -> list[str]:
        flags = set(cpu.get("flags", []))
        extensions = set(cpu.get("extensions", []))
        instructions = []
        for name, flag in (("AVX-512F", "avx512f"), ("AVX2", "avx2"), ("AVX", "avx"), ("FMA", "fma"), ("BMI1", "bmi1"), ("BMI2", "bmi2"), ("SHA-NI", "sha_ni")):
            if flag in flags or name in extensions:
                instructions.append(name)
        if any(flag in flags for flag in ("sve", "sve2")):
            instructions.append("SVE")
        if any(flag in flags for flag in ("rvv", "v")):
            instructions.append("RVV")
        if any(flag in flags for flag in ("neon", "asimd")):
            instructions.append("NEON/ASIMD")
        return self._unique(instructions)

    def _co_processor_offload(self, cpu: dict[str, Any]) -> list[str]:
        offloads = []
        if self._crypto_acceleration(cpu):
            offloads.append("crypto")
        if self._vectorization_bias(cpu) in {"avx512", "avx2", "avx", "sve", "rvv", "neon"}:
            offloads.append("vector")
        if any(flag in set(cpu.get("flags", [])) for flag in ("vmx", "svm")):
            offloads.append("virtualization")
        return self._unique(offloads)

    def _target_governor(self, vendor: str, mode: str, big_little: bool, thermal: Any, on_battery: bool) -> str:
        if on_battery or mode == "battery":
            return "schedutil"
        if isinstance(thermal, (int, float)) and thermal >= 85:
            return "schedutil"
        if mode in {"performance", "compute", "gaming", "latency"}:
            return "performance" if not big_little else "schedutil"
        if "intel" in vendor or "amd" in vendor:
            return "schedutil"
        return "schedutil"

    def _target_epp(self, mode: str, on_battery: bool, thermal: Any) -> str:
        if on_battery or mode == "battery":
            return "power"
        if isinstance(thermal, (int, float)) and thermal >= 85:
            return "balance_power"
        if mode in {"performance", "compute", "gaming", "latency"}:
            return "performance"
        return "balance_performance"

    def _target_boost(self, mode: str, thermal: Any) -> str:
        if isinstance(thermal, (int, float)) and thermal >= 90:
            return "off"
        if mode in {"battery"}:
            return "off"
        return "on"

    def _target_active_cores(self, profiles: list[CPUCoreProfile], mode: str, thermal: Any, on_battery: bool) -> int:
        total = max(len(profiles), 1)
        if mode in {"performance", "compute", "gaming", "latency"} and not on_battery:
            return total
        if on_battery or mode == "battery":
            return max(1, math.ceil(total * 0.5))
        if isinstance(thermal, (int, float)) and thermal >= 85:
            return max(1, math.ceil(total * 0.6))
        return max(1, math.ceil(total * 0.75))

    def _preferred_numa_nodes(self, cpu: dict[str, Any], memory: dict[str, Any], profiles: list[CPUCoreProfile], mode: str) -> list[str]:
        nodes = memory.get("numa_nodes", []) or []
        if not nodes:
            return ["0"]
        counts: dict[str, int] = {}
        for node in nodes:
            node_id = str(node.get("node") or len(counts))
            cpus = self._parse_cpu_list(str(node.get("cpus") or ""))
            counts[node_id] = sum(1 for profile in profiles if self._to_int(profile.cpu_id) in cpus)
        ordered = sorted(counts, key=lambda node_id: counts[node_id], reverse=True)
        if mode in {"latency", "gaming"}:
            return ordered[:1]
        return ordered or ["0"]

    def _core_parking_strategy(self, mode: str, profiles: list[CPUCoreProfile]) -> dict[str, Any]:
        performance = [profile.cpu_id for profile in profiles if profile.performance_class == "performance"]
        efficiency = [profile.cpu_id for profile in profiles if profile.performance_class == "efficiency"]
        if mode in {"battery"}:
            return {"strategy": "park-performance-cores", "park": performance[1:], "unpark": efficiency or performance[:1]}
        if mode in {"performance", "compute", "gaming", "latency"}:
            return {"strategy": "activate-all-cores", "park": [], "unpark": performance + efficiency}
        return {"strategy": "balanced-core-parking", "park": performance[math.ceil(len(performance) / 2):], "unpark": efficiency + performance[: math.ceil(len(performance) / 2)]}

    def _learning_summary(self, mode: str, cpu: dict[str, Any], profiles: list[CPUCoreProfile], tuning: dict[str, Any]) -> dict[str, Any]:
        if self.database is None:
            return {
                "samples": 0,
                "predicted_governor": tuning.get("governor"),
                "predicted_epp": tuning.get("epp"),
                "stability_bias": 0.75,
            }
        history = self.database.history(limit=160)
        related = [entry for entry in history if entry.get("kind") == "cpu_policy"]
        matching = [entry for entry in related if entry.get("payload", {}).get("policy", {}).get("mode") == mode]
        governor_counts: dict[str, int] = {}
        epp_counts: dict[str, int] = {}
        parking_counts: dict[str, int] = {}
        stable_samples = 0
        for entry in matching:
            policy = entry.get("payload", {}).get("policy", {})
            governor = policy.get("tuning", {}).get("governor")
            epp = policy.get("tuning", {}).get("epp")
            parking = policy.get("scheduling", {}).get("core_parking", {}).get("strategy")
            if governor:
                governor_counts[governor] = governor_counts.get(governor, 0) + 1
            if epp:
                epp_counts[epp] = epp_counts.get(epp, 0) + 1
            if parking:
                parking_counts[parking] = parking_counts.get(parking, 0) + 1
            if not policy.get("regression", {}).get("regression_detected"):
                stable_samples += 1
        return {
            "samples": len(matching),
            "stable_samples": stable_samples,
            "predicted_governor": max(governor_counts, key=governor_counts.get) if governor_counts else tuning.get("governor"),
            "predicted_epp": max(epp_counts, key=epp_counts.get) if epp_counts else tuning.get("epp"),
            "predicted_parking": max(parking_counts, key=parking_counts.get) if parking_counts else tuning.get("power_balance"),
            "governor_counts": governor_counts,
            "epp_counts": epp_counts,
            "parking_counts": parking_counts,
            "stability_bias": round(min(0.98, 0.55 + (stable_samples / max(1, len(matching))) * 0.35) if matching else 0.75, 3),
        }

    def _performance_ratio(self, cpu: dict[str, Any]) -> float | None:
        states = cpu.get("performance_states", {}).get("policies", []) or []
        ratios: list[float] = []
        for policy in states:
            current = self._as_float(policy.get("scaling_cur_freq"))
            maximum = self._as_float(policy.get("cpuinfo_max_freq"))
            if current and maximum and maximum > 0:
                ratios.append(current / maximum)
        if not ratios:
            return None
        return round(sum(ratios) / len(ratios), 3)

    def _regression_profile(self, snapshot: dict[str, Any], benchmarks: dict[str, Any]) -> dict[str, Any]:
        current = benchmarks.get("cpu", {}) or {}
        baseline = snapshot.get("baselines", {}).get("cpu", {}) or {}
        current_ops = self._as_float(current.get("ops_per_second"))
        baseline_ops = self._as_float(baseline.get("ops_per_second"))
        delta = None
        regression = False
        if current_ops is not None and baseline_ops not in {None, 0}:
            delta = round(((current_ops - baseline_ops) / baseline_ops) * 100.0, 2)
            regression = current_ops < baseline_ops * 0.9
        return {
            "current_ops_per_second": current_ops,
            "baseline_ops_per_second": baseline_ops,
            "delta_percent": delta,
            "regression_detected": regression,
            "note": "Current CPU benchmark is below baseline." if regression else "No CPU performance regression detected.",
        }

    def _performance_state_summary(self, cpu: dict[str, Any], tuning: dict[str, Any]) -> dict[str, Any]:
        states = cpu.get("performance_states", {}) or {}
        return {
            "available": states.get("available", False),
            "governor": tuning.get("governor"),
            "epp": tuning.get("epp"),
            "boost": tuning.get("boost"),
            "current_governors": states.get("current_governors", []),
            "boost_enabled": states.get("boost_enabled", ""),
        }

    def _warnings(self, snapshot: dict[str, Any], profiles: list[CPUCoreProfile], tuning: dict[str, Any], regression: dict[str, Any]) -> list[str]:
        warnings: list[str] = []
        health = snapshot.get("health", {})
        thermal = health.get("max_temperature_c")
        if not profiles:
            warnings.append("CPU topology was not fully detected; tuning falls back to conservative defaults.")
        if isinstance(thermal, (int, float)) and thermal >= 85:
            warnings.append("Thermal headroom is low; aggressive boosting or parking changes should be validated.")
        if regression.get("regression_detected"):
            warnings.append("Current CPU benchmark regressed against the saved baseline.")
        if tuning.get("thermal_guard"):
            warnings.append("Thermal guard is active and may reduce maximum boost behavior.")
        if snapshot.get("inventory", {}).get("cpu", {}).get("topology", {}).get("big_little_hint", {}).get("heterogeneous"):
            warnings.append("Heterogeneous big.LITTLE topology detected; pinning decisions should remain workload-aware.")
        return warnings

    def _build_actions(self, policy: CPUPolicy, cpu: dict[str, Any], memory: dict[str, Any], profiles: list[CPUCoreProfile]) -> list[CPUAction]:
        actions: list[CPUAction] = []
        governor_writes = self._governor_writes(policy.tuning.get("governor"), cpu)
        if governor_writes:
            actions.append(
                CPUAction(
                    name="set_governor",
                    target="cpufreq",
                    strategy="dynamic-frequency-scaling",
                    description="Apply the selected CPU governor across detected cpufreq policies.",
                    details={"writes": governor_writes, "value": policy.tuning.get("governor")},
                )
            )
        epp_writes = self._epp_writes(policy.tuning.get("epp"), cpu)
        if epp_writes:
            actions.append(
                CPUAction(
                    name="set_energy_preference",
                    target="cpufreq",
                    strategy="power-performance-balance",
                    description="Set energy performance preference to match workload and power state.",
                    details={"writes": epp_writes, "value": policy.tuning.get("epp")},
                )
            )
        boost_write = self._boost_write(policy.tuning.get("boost"))
        if boost_write:
            actions.append(
                CPUAction(
                    name="set_boost",
                    target="cpufreq",
                    strategy="performance-state-management",
                    description="Enable or disable CPU boost behavior for the current workload.",
                    hardware_path=boost_write["path"],
                    details={"writes": [boost_write], "value": policy.tuning.get("boost")},
                )
            )
        parking_writes = self._parking_writes(policy.scheduling.get("core_parking", {}))
        if parking_writes:
            actions.append(
                CPUAction(
                    name="core_parking",
                    target="cpu-online",
                    strategy="core-parking",
                    description="Park or activate cores according to the current performance and thermal profile.",
                    details={"writes": parking_writes, "parked": policy.tuning.get("parked_cores", [])},
                )
            )
        minmax_writes = self._frequency_bound_writes(cpu, policy)
        if minmax_writes:
            actions.append(
                CPUAction(
                    name="frequency_bounds",
                    target="cpufreq",
                    strategy="frequency-scaling-bounds",
                    description="Bias min/max frequency limits toward the selected hardware profile.",
                    details={"writes": minmax_writes},
                )
            )
        if not actions:
            actions.append(
                CPUAction(
                    name="advisory_only",
                    target="system",
                    strategy="software-fallback",
                    description="No writable CPU control surface was detected; retain advisory tuning only.",
                    details={"hotplug_ready": True},
                )
            )
        return actions

    def _apply_actions(self, actions: list[CPUAction]) -> list[CPUAction]:
        for action in actions:
            if self.dry_run:
                action.applied = False
                action.details["result"] = "dry-run"
                continue
            writes = action.details.get("writes") or []
            if writes and self._apply_writes(writes):
                action.applied = True
                action.details["result"] = "sysfs-write"
                continue
            if action.command and self._run_command(action.command):
                action.applied = True
                action.details["result"] = "command-executed"
                continue
            action.applied = False
            action.details["result"] = "unapplied"
        return actions

    def _governor_writes(self, governor: str | None, cpu: dict[str, Any]) -> list[dict[str, str]]:
        if not governor:
            return []
        policies = cpu.get("performance_states", {}).get("policies", []) or []
        return [
            {
                "path": f"/sys/devices/system/cpu/cpufreq/{policy.get('policy', 'policy0')}/scaling_governor",
                "value": governor,
            }
            for policy in policies
            if policy.get("policy")
        ]

    def _epp_writes(self, epp: str | None, cpu: dict[str, Any]) -> list[dict[str, str]]:
        if not epp:
            return []
        policies = cpu.get("performance_states", {}).get("policies", []) or []
        return [
            {
                "path": f"/sys/devices/system/cpu/cpufreq/{policy.get('policy', 'policy0')}/energy_performance_preference",
                "value": epp,
            }
            for policy in policies
            if policy.get("policy")
        ]

    def _boost_write(self, boost: str | None) -> dict[str, str] | None:
        if boost not in {"on", "off"}:
            return None
        path = Path("/sys/devices/system/cpu/cpufreq/boost")
        if not path.exists():
            return None
        return {"path": str(path), "value": "1" if boost == "on" else "0"}

    def _parking_writes(self, parking: dict[str, Any]) -> list[dict[str, str]]:
        writes: list[dict[str, str]] = []
        for cpu_id in parking.get("park", []) or []:
            path = Path(f"/sys/devices/system/cpu/cpu{cpu_id}/online")
            if path.exists() and cpu_id not in {"0", 0}:  # never park cpu0
                writes.append({"path": str(path), "value": "0"})
        for cpu_id in parking.get("unpark", []) or []:
            path = Path(f"/sys/devices/system/cpu/cpu{cpu_id}/online")
            if path.exists():
                writes.append({"path": str(path), "value": "1"})
        return writes

    def _frequency_bound_writes(self, cpu: dict[str, Any], policy: CPUPolicy) -> list[dict[str, str]]:
        writes: list[dict[str, str]] = []
        perf_states = cpu.get("performance_states", {}).get("policies", []) or []
        mode = policy.mode
        if not perf_states:
            return writes
        for perf_state in perf_states:
            policy_name = perf_state.get("policy")
            if not policy_name:
                continue
            max_freq = perf_state.get("cpuinfo_max_freq")
            min_freq = perf_state.get("cpuinfo_min_freq")
            if not max_freq or not min_freq:
                continue
            target_min, target_max = self._frequency_targets(mode, perf_state)
            writes.append({"path": f"/sys/devices/system/cpu/cpufreq/{policy_name}/scaling_min_freq", "value": target_min})
            writes.append({"path": f"/sys/devices/system/cpu/cpufreq/{policy_name}/scaling_max_freq", "value": target_max})
        return writes

    def _frequency_targets(self, mode: str, perf_state: dict[str, Any]) -> tuple[str, str]:
        max_freq = self._as_int(perf_state.get("cpuinfo_max_freq"))
        min_freq = self._as_int(perf_state.get("cpuinfo_min_freq"))
        cur_freq = self._as_int(perf_state.get("scaling_cur_freq")) or max_freq
        if not max_freq or not min_freq:
            return str(min_freq or 0), str(max_freq or 0)
        if mode in {"performance", "compute", "gaming", "latency"}:
            return str(max(min_freq, int(max_freq * 0.9))), str(max_freq)
        if mode == "battery":
            return str(min_freq), str(max(min_freq, int(max_freq * 0.65)))
        if mode == "thermal":
            return str(min_freq), str(max(min_freq, int(cur_freq * 0.8)))
        return str(max(min_freq, int(max_freq * 0.75))), str(max_freq)

    def _apply_writes(self, writes: list[dict[str, str]]) -> bool:
        applied_any = False
        for write in writes:
            path = Path(write["path"])
            value = write["value"]
            if not path.exists():
                continue
            try:
                path.write_text(str(value), encoding="utf-8")
                applied_any = True
            except OSError:
                continue
        return applied_any

    def _run_command(self, command: str) -> bool:
        argv = shlex.split(command)
        if not argv or not command_exists(argv[0]):
            return False
        try:
            completed = subprocess.run(argv, check=False, capture_output=True, text=True, timeout=15.0)
        except (OSError, subprocess.TimeoutExpired):
            return False
        return completed.returncode == 0

    def _current_governor(self, cpu: dict[str, Any]) -> str | None:
        states = cpu.get("performance_states", {}).get("policies", []) or []
        governors = [str(state.get("scaling_governor") or "") for state in states if state.get("scaling_governor")]
        if not governors:
            return None
        return max(set(governors), key=governors.count)

    def _performance_class(self, capacity: int | None, max_capacity: int | None, min_capacity: int | None, big_little: bool) -> str:
        if capacity is None or not big_little:
            return "balanced"
        if max_capacity is not None and capacity >= max_capacity:
            return "performance"
        if min_capacity is not None and capacity <= min_capacity:
            return "efficiency"
        return "balanced"

    def _is_core_active(self, cpu_id: str) -> bool:
        path = Path(f"/sys/devices/system/cpu/cpu{cpu_id}/online")
        if not path.exists():
            return True
        return read_text(path, "1") != "0"

    def _numa_node_for_cpu(self, cpu_id: str, memory: dict[str, Any]) -> str:
        for node in memory.get("numa_nodes", []) or []:
            cpus = self._parse_cpu_list(str(node.get("cpus") or ""))
            if self._to_int(cpu_id) in cpus:
                return str(node.get("node") or "0")
        return "0"

    def _on_battery(self, memory: dict[str, Any]) -> bool:
        # CPU policy only has access to memory inventory here; use CPU freq state for power-source hints if present.
        return False

    def _intel(self, cpu: dict[str, Any]) -> bool:
        vendor = str(cpu.get("vendor") or "").lower()
        return "intel" in vendor or "genuineintel" in vendor

    def _amd(self, cpu: dict[str, Any]) -> bool:
        vendor = str(cpu.get("vendor") or "").lower()
        return "amd" in vendor or "authenticamd" in vendor

    def _arm(self, cpu: dict[str, Any]) -> bool:
        arch = str(cpu.get("architecture") or "").lower()
        return arch.startswith("arm")

    def _parse_cpu_list(self, value: str) -> list[int]:
        cpus: list[int] = []
        for part in value.split(","):
            part = part.strip()
            if not part:
                continue
            if "-" in part:
                start, end = part.split("-", 1)
                if start.isdigit() and end.isdigit():
                    cpus.extend(range(int(start), int(end) + 1))
            elif part.isdigit():
                cpus.append(int(part))
        return cpus

    def _as_int(self, value: Any) -> int | None:
        if value in {None, ""}:
            return None
        try:
            return int(float(str(value)))
        except (TypeError, ValueError):
            return None

    def _as_float(self, value: Any) -> float | None:
        if value in {None, ""}:
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def _to_int(self, value: Any) -> int | None:
        try:
            return int(str(value))
        except (TypeError, ValueError):
            return None

    def _unique(self, values: list[str]) -> list[str]:
        seen: set[str] = set()
        ordered: list[str] = []
        for value in values:
            if value and value not in seen:
                seen.add(value)
                ordered.append(value)
        return ordered

    def _intel_profile(self, vendor: str, cpu: dict[str, Any]) -> dict[str, Any]:
        flags = set(cpu.get("flags", []))
        return {
            "detected": "intel" in vendor or "genuineintel" in vendor,
            "pstate_driver": "intel_pstate" if "intel" in vendor or "genuineintel" in vendor else "generic",
            "preferred_governor": "performance" if flags & {"avx2", "avx512f"} else "schedutil",
            "preferred_epp": "performance",
            "microcode_hint": "intel-microcode" if "intel" in vendor or "genuineintel" in vendor else None,
        }

    def _amd_profile(self, vendor: str, cpu: dict[str, Any]) -> dict[str, Any]:
        flags = set(cpu.get("flags", []))
        return {
            "detected": "amd" in vendor or "authenticamd" in vendor,
            "pstate_driver": "amd_pstate" if "amd" in vendor or "authenticamd" in vendor else "generic",
            "preferred_governor": "performance" if flags & {"avx2", "fma"} else "schedutil",
            "preferred_epp": "balance_performance",
            "microcode_hint": "amd-ucode" if "amd" in vendor or "authenticamd" in vendor else None,
        }

    def _arm_profile(self, arch: str, cpu: dict[str, Any]) -> dict[str, Any]:
        flags = set(cpu.get("flags", []))
        return {
            "detected": arch.startswith("arm"),
            "preferred_governor": "schedutil",
            "preferred_epp": "balance_performance" if flags & {"sve", "sve2"} else "balance_power",
            "big_little_supported": bool(cpu.get("topology", {}).get("big_little_hint", {}).get("heterogeneous")),
        }

    def _vectorization_bias(self, cpu: dict[str, Any]) -> str:
        extensions = set(cpu.get("extensions", []))
        flags = set(cpu.get("flags", []))
        if "AVX-512F" in extensions:
            return "avx512"
        if "AVX2" in extensions:
            return "avx2"
        if "AVX" in extensions:
            return "avx"
        if any(flag in flags for flag in ("sve2", "sve")):
            return "sve"
        if any(flag in flags for flag in ("rvv", "v")):
            return "rvv"
        if any(flag in flags for flag in ("neon", "asimd")):
            return "neon"
        return "scalar"

    def _crypto_acceleration(self, cpu: dict[str, Any]) -> bool:
        features = cpu.get("security_features", {}) or {}
        flags = set(cpu.get("flags", []))
        return bool(features.get("aes_acceleration") or features.get("arm_crypto") or "sha_ni" in flags)

    def _co_processor_offload(self, cpu: dict[str, Any]) -> list[str]:
        offloads = []
        if self._crypto_acceleration(cpu):
            offloads.append("crypto")
        if self._vectorization_bias(cpu) in {"avx512", "avx2", "avx", "sve", "rvv", "neon"}:
            offloads.append("vector")
        if any(flag in set(cpu.get("flags", [])) for flag in ("vmx", "svm")):
            offloads.append("virtualization")
        return self._unique(offloads)

    def _performance_class(self, capacity: int | None, max_capacity: int | None, min_capacity: int | None, big_little: bool) -> str:
        if capacity is None or not big_little:
            return "balanced"
        if max_capacity is not None and capacity >= max_capacity:
            return "performance"
        if min_capacity is not None and capacity <= min_capacity:
            return "efficiency"
        return "balanced"

    def _battery_hint(self, snapshot: dict[str, Any]) -> bool:
        power_supplies = snapshot.get("inventory", {}).get("sensors", {}).get("power_supplies", []) or []
        return any(str(entry.get("type", "")).lower() == "battery" and str(entry.get("online", "")).strip() != "1" for entry in power_supplies)

    def _cpu_summary(self, cpu: dict[str, Any], memory: dict[str, Any], profiles: list[CPUCoreProfile]) -> dict[str, Any]:
        active = sum(1 for profile in profiles if profile.active)
        return {
            "logical_cores": cpu.get("logical_cores"),
            "active_cores": active,
            "parkable_cores": max(len(profiles) - active, 0),
            "numa_nodes": len(memory.get("numa_nodes", []) or []),
            "extensions": cpu.get("extensions", []),
            "big_little": cpu.get("topology", {}).get("big_little_hint", {}).get("heterogeneous", False),
        }

    def _frequency_targets(self, mode: str, perf_state: dict[str, Any]) -> tuple[str, str]:
        max_freq = self._as_int(perf_state.get("cpuinfo_max_freq"))
        min_freq = self._as_int(perf_state.get("cpuinfo_min_freq"))
        cur_freq = self._as_int(perf_state.get("scaling_cur_freq")) or max_freq
        if not max_freq or not min_freq:
            return str(min_freq or 0), str(max_freq or 0)
        if mode in {"performance", "compute", "gaming", "latency"}:
            return str(max(min_freq, int(max_freq * 0.9))), str(max_freq)
        if mode == "battery":
            return str(min_freq), str(max(min_freq, int(max_freq * 0.65)))
        if mode == "thermal":
            return str(min_freq), str(max(min_freq, int(cur_freq * 0.8)))
        return str(max(min_freq, int(max_freq * 0.75))), str(max_freq)

    def _performance_ratio(self, cpu: dict[str, Any]) -> float | None:
        states = cpu.get("performance_states", {}).get("policies", []) or []
        ratios: list[float] = []
        for policy in states:
            current = self._as_float(policy.get("scaling_cur_freq"))
            maximum = self._as_float(policy.get("cpuinfo_max_freq"))
            if current and maximum and maximum > 0:
                ratios.append(current / maximum)
        if not ratios:
            return None
        return round(sum(ratios) / len(ratios), 3)

    def _current_governor(self, cpu: dict[str, Any]) -> str | None:
        states = cpu.get("performance_states", {}).get("policies", []) or []
        governors = [str(state.get("scaling_governor") or "") for state in states if state.get("scaling_governor")]
        if not governors:
            return None
        return max(set(governors), key=governors.count)

    def _frequency_targets(self, mode: str, perf_state: dict[str, Any]) -> tuple[str, str]:
        max_freq = self._as_int(perf_state.get("cpuinfo_max_freq"))
        min_freq = self._as_int(perf_state.get("cpuinfo_min_freq"))
        cur_freq = self._as_int(perf_state.get("scaling_cur_freq")) or max_freq
        if not max_freq or not min_freq:
            return str(min_freq or 0), str(max_freq or 0)
        if mode in {"performance", "compute", "gaming", "latency"}:
            return str(max(min_freq, int(max_freq * 0.9))), str(max_freq)
        if mode == "battery":
            return str(min_freq), str(max(min_freq, int(max_freq * 0.65)))
        if mode == "thermal":
            return str(min_freq), str(max(min_freq, int(cur_freq * 0.8)))
        return str(max(min_freq, int(max_freq * 0.75))), str(max_freq)

    def _governor_writes(self, governor: str | None, cpu: dict[str, Any]) -> list[dict[str, str]]:
        if not governor:
            return []
        policies = cpu.get("performance_states", {}).get("policies", []) or []
        return [
            {"path": f"/sys/devices/system/cpu/cpufreq/{policy.get('policy', 'policy0')}/scaling_governor", "value": governor}
            for policy in policies
            if policy.get("policy")
        ]

    def _epp_writes(self, epp: str | None, cpu: dict[str, Any]) -> list[dict[str, str]]:
        if not epp:
            return []
        policies = cpu.get("performance_states", {}).get("policies", []) or []
        return [
            {"path": f"/sys/devices/system/cpu/cpufreq/{policy.get('policy', 'policy0')}/energy_performance_preference", "value": epp}
            for policy in policies
            if policy.get("policy")
        ]

    def _boost_write(self, boost: str | None) -> dict[str, str] | None:
        if boost not in {"on", "off"}:
            return None
        path = Path("/sys/devices/system/cpu/cpufreq/boost")
        if not path.exists():
            return None
        return {"path": str(path), "value": "1" if boost == "on" else "0"}

    def _parking_writes(self, parking: dict[str, Any]) -> list[dict[str, str]]:
        writes: list[dict[str, str]] = []
        for cpu_id in parking.get("park", []) or []:
            path = Path(f"/sys/devices/system/cpu/cpu{cpu_id}/online")
            if path.exists() and str(cpu_id) != "0":
                writes.append({"path": str(path), "value": "0"})
        for cpu_id in parking.get("unpark", []) or []:
            path = Path(f"/sys/devices/system/cpu/cpu{cpu_id}/online")
            if path.exists():
                writes.append({"path": str(path), "value": "1"})
        return writes

    def _apply_writes(self, writes: list[dict[str, str]]) -> bool:
        applied_any = False
        for write in writes:
            path = Path(write["path"])
            value = write["value"]
            if not path.exists():
                continue
            try:
                path.write_text(str(value), encoding="utf-8")
                applied_any = True
            except OSError:
                continue
        return applied_any

    def _run_command(self, command: str) -> bool:
        argv = shlex.split(command)
        if not argv or not command_exists(argv[0]):
            return False
        try:
            completed = subprocess.run(argv, check=False, capture_output=True, text=True, timeout=15.0)
        except (OSError, subprocess.TimeoutExpired):
            return False
        return completed.returncode == 0

    def _parse_cpu_list(self, value: str) -> list[int]:
        cpus: list[int] = []
        for part in value.split(","):
            part = part.strip()
            if not part:
                continue
            if "-" in part:
                start, end = part.split("-", 1)
                if start.isdigit() and end.isdigit():
                    cpus.extend(range(int(start), int(end) + 1))
            elif part.isdigit():
                cpus.append(int(part))
        return cpus

    def _to_int(self, value: Any) -> int | None:
        try:
            return int(str(value))
        except (TypeError, ValueError):
            return None

    def _preferred_numa_nodes(self, cpu: dict[str, Any], memory: dict[str, Any], profiles: list[CPUCoreProfile], mode: str) -> list[str]:
        nodes = memory.get("numa_nodes", []) or []
        if not nodes:
            return ["0"]
        counts: dict[str, int] = {}
        for node in nodes:
            node_id = str(node.get("node") or len(counts))
            cpus = self._parse_cpu_list(str(node.get("cpus") or ""))
            counts[node_id] = sum(1 for profile in profiles if self._to_int(profile.cpu_id) in cpus)
        ordered = sorted(counts, key=lambda node_id: counts[node_id], reverse=True)
        if mode in {"latency", "gaming"}:
            return ordered[:1]
        return ordered or ["0"]

    def _core_parking_strategy(self, mode: str, profiles: list[CPUCoreProfile]) -> dict[str, Any]:
        performance = [profile.cpu_id for profile in profiles if profile.performance_class == "performance"]
        efficiency = [profile.cpu_id for profile in profiles if profile.performance_class == "efficiency"]
        if mode == "battery":
            return {"strategy": "park-performance-cores", "park": performance[1:], "unpark": efficiency or performance[:1]}
        if mode in {"performance", "compute", "gaming", "latency"}:
            return {"strategy": "activate-all-cores", "park": [], "unpark": performance + efficiency}
        return {"strategy": "balanced-core-parking", "park": performance[math.ceil(len(performance) / 2):], "unpark": efficiency + performance[: math.ceil(len(performance) / 2)]}

    def _battery_hint(self, snapshot: dict[str, Any]) -> bool:
        power_supplies = snapshot.get("inventory", {}).get("sensors", {}).get("power_supplies", []) or []
        return any(str(entry.get("type", "")).lower() == "battery" and str(entry.get("online", "")).strip() != "1" for entry in power_supplies)


def generate_cpu_policy(snapshot: dict[str, Any], mode: str = "performance") -> dict[str, Any]:
    return CPUOptimizationEngine.generate_from_snapshot(snapshot, mode=mode).to_dict()
