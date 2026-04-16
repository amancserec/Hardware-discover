from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .database import HardwareDatabase


@dataclass(slots=True)
class MemoryNodeProfile:
    node_id: str
    cpu_list: str
    total_mb: float | None
    free_mb: float | None
    performance_weight: float
    allocation_mode: str
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "node_id": self.node_id,
            "cpu_list": self.cpu_list,
            "total_mb": self.total_mb,
            "free_mb": self.free_mb,
            "performance_weight": self.performance_weight,
            "allocation_mode": self.allocation_mode,
            "notes": self.notes,
        }


@dataclass(slots=True)
class MemoryAction:
    name: str
    target: str
    strategy: str
    description: str
    path: str | None = None
    command: str | None = None
    applied: bool = False
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "target": self.target,
            "strategy": self.strategy,
            "description": self.description,
            "path": self.path,
            "command": self.command,
            "applied": self.applied,
            "details": self.details,
        }


@dataclass(slots=True)
class MemoryPolicy:
    mode: str
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    policy_name: str = "hardware-optimized-memory-management"
    memory_profile: dict[str, Any] = field(default_factory=dict)
    node_profiles: list[MemoryNodeProfile] = field(default_factory=list)
    huge_pages: dict[str, Any] = field(default_factory=dict)
    swappiness: dict[str, Any] = field(default_factory=dict)
    page_cache: dict[str, Any] = field(default_factory=dict)
    compression: dict[str, Any] = field(default_factory=dict)
    numa: dict[str, Any] = field(default_factory=dict)
    ecc: dict[str, Any] = field(default_factory=dict)
    power: dict[str, Any] = field(default_factory=dict)
    learning: dict[str, Any] = field(default_factory=dict)
    failure_prediction: dict[str, Any] = field(default_factory=dict)
    tuning: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    adaptation: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "created_at": self.created_at,
            "policy_name": self.policy_name,
            "memory_profile": self.memory_profile,
            "node_profiles": [profile.to_dict() for profile in self.node_profiles],
            "huge_pages": self.huge_pages,
            "swappiness": self.swappiness,
            "page_cache": self.page_cache,
            "compression": self.compression,
            "numa": self.numa,
            "ecc": self.ecc,
            "power": self.power,
            "learning": self.learning,
            "failure_prediction": self.failure_prediction,
            "tuning": self.tuning,
            "warnings": self.warnings,
            "adaptation": self.adaptation,
            "text": self.to_text(),
        }

    def to_text(self) -> str:
        lines = [
            f"# Memory policy: {self.policy_name}",
            f"# mode={self.mode}",
            "",
            "[Memory profile]",
        ]
        for key, value in self.memory_profile.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Node profiles]")
        for profile in self.node_profiles:
            lines.append(
                f"- node {profile.node_id}: total={profile.total_mb}MB free={profile.free_mb}MB weight={profile.performance_weight} mode={profile.allocation_mode}"
            )
        lines.append("")
        lines.append("[Huge pages]")
        for key, value in self.huge_pages.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Swappiness]")
        for key, value in self.swappiness.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Page cache]")
        for key, value in self.page_cache.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Compression]")
        for key, value in self.compression.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[NUMA]")
        for key, value in self.numa.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[ECC]")
        for key, value in self.ecc.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Power]")
        for key, value in self.power.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Learning]")
        for key, value in self.learning.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Failure prediction]")
        for key, value in self.failure_prediction.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Tuning]")
        for key, value in self.tuning.items():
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
class MemoryDecision:
    policy: MemoryPolicy
    applied: bool
    dry_run: bool
    actions: list[MemoryAction] = field(default_factory=list)
    learning: dict[str, Any] = field(default_factory=dict)
    memory_summary: dict[str, Any] = field(default_factory=dict)
    events: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "policy": self.policy.to_dict(),
            "applied": self.applied,
            "dry_run": self.dry_run,
            "actions": [action.to_dict() for action in self.actions],
            "learning": self.learning,
            "memory_summary": self.memory_summary,
            "events": self.events,
        }


class MemoryManagementEngine:
    def __init__(self, database: HardwareDatabase | None, apply_changes: bool = False, dry_run: bool = True) -> None:
        self.database = database
        self.apply_changes = apply_changes
        self.dry_run = dry_run
        self._last_fingerprint: str | None = None

    @classmethod
    def generate_from_snapshot(cls, snapshot: dict[str, Any], mode: str = "balanced") -> MemoryDecision:
        engine = cls(database=None, apply_changes=False, dry_run=True)
        return engine.decide(snapshot, mode=mode)

    def decide(self, snapshot: dict[str, Any], mode: str = "balanced") -> MemoryDecision:
        inventory = snapshot.get("inventory", {})
        cpu = inventory.get("cpu", {})
        memory = inventory.get("memory", {})
        sensors = inventory.get("sensors", {})
        benchmarks = snapshot.get("benchmarks", {})

        node_profiles = self._node_profiles(memory, cpu, mode)
        memory_profile = self._memory_profile(memory, cpu, mode)
        huge_pages = self._huge_page_profile(memory, cpu, mode)
        swappiness = self._swappiness_profile(memory, cpu, mode)
        page_cache = self._page_cache_profile(memory, cpu, mode)
        compression = self._compression_profile(memory, mode)
        numa = self._numa_profile(memory, cpu, mode, node_profiles)
        ecc = self._ecc_profile(memory, sensors)
        power = self._power_profile(memory, sensors, mode)
        learning = self._learning_summary(mode, memory, huge_pages, swappiness)
        failure_prediction = self._failure_prediction(snapshot, memory, sensors)
        tuning = self._tuning_summary(memory_profile, huge_pages, swappiness, page_cache, compression, numa, ecc, power)
        warnings = self._warnings(snapshot, memory, ecc, failure_prediction, huge_pages)
        adaptation = self._adaptation_summary(memory, cpu, mode, page_cache, numa, power)

        policy = MemoryPolicy(
            mode=mode,
            memory_profile=memory_profile,
            node_profiles=node_profiles,
            huge_pages=huge_pages,
            swappiness=swappiness,
            page_cache=page_cache,
            compression=compression,
            numa=numa,
            ecc=ecc,
            power=power,
            learning=learning,
            failure_prediction=failure_prediction,
            tuning=tuning,
            warnings=warnings,
            adaptation=adaptation,
        )
        actions = self._build_actions(policy)
        events = self._events(snapshot, policy, failure_prediction)

        fingerprint = str(snapshot.get("fingerprint") or "")
        if self._last_fingerprint and fingerprint and fingerprint != self._last_fingerprint:
            events.append("hardware-change-detected")
            policy.warnings.append("Hardware fingerprint changed; memory policy was re-evaluated.")
        if fingerprint:
            self._last_fingerprint = fingerprint

        applied = False
        if self.apply_changes:
            actions = self._apply_actions(actions)
            applied = any(action.applied for action in actions)

        decision = MemoryDecision(
            policy=policy,
            applied=applied,
            dry_run=self.dry_run,
            actions=actions,
            learning=learning,
            memory_summary=self._memory_summary(memory, node_profiles),
            events=events,
        )
        self._persist(decision)
        return decision

    def _memory_profile(self, memory: dict[str, Any], cpu: dict[str, Any], mode: str) -> dict[str, Any]:
        total_mb = self._as_float(memory.get("total_mb")) or 0.0
        available_mb = self._as_float(memory.get("available_mb")) or 0.0
        channels = memory.get("channels", []) or []
        cache_hierarchy = cpu.get("cache_hierarchy", {}) or {}
        size_class = self._size_class(total_mb)
        return {
            "total_mb": total_mb,
            "available_mb": available_mb,
            "size_class": size_class,
            "channel_count": len(channels),
            "multi_channel": len(channels) > 1,
            "cache_levels": {
                "l1": cache_hierarchy.get("l1_count", 0),
                "l2": cache_hierarchy.get("l2_count", 0),
                "l3": cache_hierarchy.get("l3_count", 0),
            },
            "cache_hierarchy_utilization": self._cache_hierarchy_utilization(cache_hierarchy, mode),
            "ram_pressure": self._ram_pressure(total_mb, available_mb),
            "recommended_page_cache_bias": self._page_cache_bias(size_class, mode, len(channels), cache_hierarchy),
        }

    def _node_profiles(self, memory: dict[str, Any], cpu: dict[str, Any], mode: str) -> list[MemoryNodeProfile]:
        nodes = memory.get("numa_nodes", []) or []
        total_mb = self._as_float(memory.get("total_mb")) or 0.0
        available_mb = self._as_float(memory.get("available_mb")) or 0.0
        cpu_topology = cpu.get("topology", {}) or {}
        core_groups = cpu_topology.get("core_groups", []) or []
        profiles: list[MemoryNodeProfile] = []
        for node in nodes:
            node_id = str(node.get("node") or len(profiles))
            node_total = self._memory_node_total(node.get("meminfo", ""))
            cpu_list = str(node.get("cpus") or "")
            perf_weight = self._numa_weight(node_id, cpu_list, core_groups, mode)
            allocation_mode = "interleave" if mode in {"compute", "server"} else ("preferred" if mode in {"latency", "gaming"} else "balanced")
            notes = []
            if len(nodes) > 1:
                notes.append("NUMA node is part of a multi-node system.")
            if allocation_mode == "preferred":
                notes.append("Prefer local allocations for latency-sensitive memory usage.")
            if total_mb and available_mb and available_mb / max(total_mb, 1.0) < 0.1:
                notes.append("Low free memory observed; expect reclamation pressure.")
            profiles.append(
                MemoryNodeProfile(
                    node_id=node_id,
                    cpu_list=cpu_list,
                    total_mb=node_total,
                    free_mb=self._node_free_mb(node.get("meminfo", "")),
                    performance_weight=perf_weight,
                    allocation_mode=allocation_mode,
                    notes=notes,
                )
            )
        if not profiles:
            profiles.append(
                MemoryNodeProfile(
                    node_id="0",
                    cpu_list="0",
                    total_mb=total_mb or None,
                    free_mb=available_mb or None,
                    performance_weight=1.0,
                    allocation_mode="balanced",
                    notes=["NUMA topology was not exposed; using a single-node fallback."],
                )
            )
        return profiles

    def _huge_page_profile(self, memory: dict[str, Any], cpu: dict[str, Any], mode: str) -> dict[str, Any]:
        total_mb = self._as_float(memory.get("total_mb")) or 0.0
        size_class = self._size_class(total_mb)
        arch = str(cpu.get("architecture") or "").lower()
        if size_class == "small":
            hugepage_mode = "madvise"
            nr_hugepages = 0
        elif mode in {"performance", "compute", "server", "gaming"}:
            hugepage_mode = "always"
            nr_hugepages = max(0, int(total_mb // 2048) if total_mb else 0)
        elif mode == "battery":
            hugepage_mode = "madvise"
            nr_hugepages = max(0, int(total_mb // 4096) if total_mb else 0)
        else:
            hugepage_mode = "madvise"
            nr_hugepages = max(0, int(total_mb // 3072) if total_mb else 0)
        if arch in {"arm64", "arm"} and mode == "battery":
            hugepage_mode = "madvise"
        return {
            "transparent_hugepage": hugepage_mode,
            "nr_hugepages": nr_hugepages,
            "defrag": "always" if mode in {"performance", "compute", "server"} else "madvise",
            "hugepage_size": "2MB",
            "auto_configured": True,
            "reason": "size-and-workload tuned",
        }

    def _swappiness_profile(self, memory: dict[str, Any], cpu: dict[str, Any], mode: str) -> dict[str, Any]:
        total_mb = self._as_float(memory.get("total_mb")) or 0.0
        pressure = self._ram_pressure(total_mb, self._as_float(memory.get("available_mb")) or 0.0)
        if mode in {"performance", "latency", "gaming", "compute"}:
            value = 10 if total_mb >= 16384 else 20
        elif mode == "battery":
            value = 40 if total_mb >= 8192 else 60
        else:
            value = 30 if total_mb >= 8192 else 45
        if pressure > 0.75:
            value = min(80, value + 10)
        cache_hierarchy = cpu.get("cache_hierarchy", {}) or {}
        if cache_hierarchy.get("l3_count", 0) > 0 and total_mb >= 32768:
            value = max(5, value - 5)
        return {
            "swappiness": value,
            "vfs_cache_pressure": 50 if mode in {"performance", "compute", "server"} else 80 if mode == "battery" else 65,
            "dirty_ratio": 15 if mode in {"performance", "compute", "server"} else 10 if mode in {"latency", "gaming"} else 20,
            "dirty_background_ratio": 5 if mode in {"performance", "compute", "server"} else 3 if mode in {"latency", "gaming"} else 10,
        }

    def _page_cache_profile(self, memory: dict[str, Any], cpu: dict[str, Any], mode: str) -> dict[str, Any]:
        total_mb = self._as_float(memory.get("total_mb")) or 0.0
        available_mb = self._as_float(memory.get("available_mb")) or 0.0
        cache_hierarchy = cpu.get("cache_hierarchy", {}) or {}
        page_cache_bias = self._page_cache_bias(self._size_class(total_mb), mode, len(memory.get("channels", []) or []), cache_hierarchy)
        reuse_score = round(min(1.0, max(0.0, (available_mb / max(total_mb, 1.0)) + (0.15 if cache_hierarchy.get("l3_count", 0) else 0.0))), 3)
        return {
            "page_cache_bias": page_cache_bias,
            "cache_pressure": 50 if mode in {"performance", "compute", "server"} else 80 if mode == "battery" else 65,
            "memory_reclaim_priority": "pagecache" if total_mb >= 16384 else "mixed",
            "reuse_score": reuse_score,
        }

    def _compression_profile(self, memory: dict[str, Any], mode: str) -> dict[str, Any]:
        total_mb = self._as_float(memory.get("total_mb")) or 0.0
        pressure = self._ram_pressure(total_mb, self._as_float(memory.get("available_mb")) or 0.0)
        enable_zswap = pressure > 0.35 or mode in {"battery", "balanced"}
        enable_zram = total_mb < 8192 or mode == "battery"
        return {
            "zswap_enabled": enable_zswap,
            "zswap_compressor": "zstd" if total_mb >= 8192 else "lz4",
            "zswap_max_pool_percent": 20 if mode in {"performance", "compute", "server"} else 10 if mode == "latency" else 15,
            "zram_enabled": enable_zram,
            "zram_disks": 1 if enable_zram else 0,
            "compression_bias": "latency" if mode in {"latency", "gaming"} else "throughput" if mode in {"performance", "compute", "server"} else "power",
        }

    def _numa_profile(self, memory: dict[str, Any], cpu: dict[str, Any], mode: str, node_profiles: list[MemoryNodeProfile]) -> dict[str, Any]:
        nodes = memory.get("numa_nodes", []) or []
        balanced = len(nodes) > 1
        node_weights = {profile.node_id: round(profile.performance_weight, 3) for profile in node_profiles}
        return {
            "balanced": balanced,
            "preferred_policy": "interleave" if mode in {"compute", "server"} and balanced else "preferred" if mode in {"latency", "gaming"} and balanced else "local",
            "node_weights": node_weights,
            "numa_balancing_enabled": balanced,
            "cache_affinity": self._cache_affinity(cpu, node_profiles),
        }

    def _ecc_profile(self, memory: dict[str, Any], sensors: dict[str, Any]) -> dict[str, Any]:
        ecc = memory.get("ecc", {}) or {}
        temp = memory.get("memory_temperature_c")
        return {
            "supported": bool(ecc.get("present")),
            "type": ecc.get("type", "unknown"),
            "configured_speed_mt_s": ecc.get("configured_speed_mt_s"),
            "monitoring_enabled": bool(ecc.get("present")),
            "memory_temperature_c": temp,
            "thermal_alert": isinstance(temp, (int, float)) and temp >= 80,
            "sensor_crosscheck": self._sensor_crosscheck(sensors),
        }

    def _power_profile(self, memory: dict[str, Any], sensors: dict[str, Any], mode: str) -> dict[str, Any]:
        power_source = self._power_source(sensors)
        on_battery = power_source == "battery"
        return {
            "power_source": power_source,
            "on_battery": on_battery,
            "power_saving_mode": on_battery or mode == "battery",
            "memory_compression_priority": "high" if on_battery or mode == "battery" else "medium",
            "cache_reclaim_priority": "high" if on_battery else "medium",
        }

    def _failure_prediction(self, snapshot: dict[str, Any], memory: dict[str, Any], sensors: dict[str, Any]) -> dict[str, Any]:
        total_mb = self._as_float(memory.get("total_mb")) or 0.0
        available_mb = self._as_float(memory.get("available_mb")) or 0.0
        temperature = memory.get("memory_temperature_c")
        ecc = memory.get("ecc", {}) or {}
        baseline = snapshot.get("baselines", {}).get("memory", {}) or {}
        current_bandwidth = self._as_float(snapshot.get("benchmarks", {}).get("memory", {}).get("bandwidth_mb_s"))
        baseline_bandwidth = self._as_float(baseline.get("bandwidth_mb_s"))
        risk = 0.1
        if total_mb and available_mb / max(total_mb, 1.0) < 0.1:
            risk += 0.25
        if isinstance(temperature, (int, float)) and temperature >= 80:
            risk += 0.2
        if not ecc.get("present") and total_mb >= 32768:
            risk += 0.1
        if current_bandwidth is not None and baseline_bandwidth not in {None, 0} and current_bandwidth < baseline_bandwidth * 0.9:
            risk += 0.15
        return {
            "risk_score": round(min(1.0, risk), 3),
            "regression_detected": current_bandwidth is not None and baseline_bandwidth not in {None, 0} and current_bandwidth < baseline_bandwidth * 0.9,
            "baseline_bandwidth_mb_s": baseline_bandwidth,
            "current_bandwidth_mb_s": current_bandwidth,
            "recommendation": "increase monitoring and reduce aggressive caching" if risk >= 0.5 else "normal monitoring",
            "memory_temperature_c": temperature,
            "ecc_present": bool(ecc.get("present")),
            "sensor_crosscheck": self._sensor_crosscheck(sensors),
        }

    def _tuning_summary(
        self,
        memory_profile: dict[str, Any],
        huge_pages: dict[str, Any],
        swappiness: dict[str, Any],
        page_cache: dict[str, Any],
        compression: dict[str, Any],
        numa: dict[str, Any],
        ecc: dict[str, Any],
        power: dict[str, Any],
    ) -> dict[str, Any]:
        return {
            "page_cache_bias": memory_profile.get("recommended_page_cache_bias"),
            "huge_page_mode": huge_pages.get("transparent_hugepage"),
            "swappiness": swappiness.get("swappiness"),
            "compression_enabled": compression.get("zswap_enabled") or compression.get("zram_enabled"),
            "numa_policy": numa.get("preferred_policy"),
            "ecc_monitoring": ecc.get("monitoring_enabled"),
            "power_source": power.get("power_source"),
        }

    def _learning_summary(self, mode: str, memory: dict[str, Any], huge_pages: dict[str, Any], swappiness: dict[str, Any]) -> dict[str, Any]:
        if self.database is None:
            return {
                "samples": 0,
                "predicted_swappiness": swappiness.get("swappiness"),
                "predicted_hugepage_mode": huge_pages.get("transparent_hugepage"),
                "stability_bias": 0.75,
            }
        history = self.database.history(limit=160)
        related = [entry for entry in history if entry.get("kind") == "memory_policy"]
        matching = [entry for entry in related if entry.get("payload", {}).get("policy", {}).get("mode") == mode]
        swappiness_values: list[int] = []
        hugepage_modes: dict[str, int] = {}
        stable_samples = 0
        for entry in matching:
            policy = entry.get("payload", {}).get("policy", {})
            sw = policy.get("swappiness", {}).get("swappiness")
            huge = policy.get("huge_pages", {}).get("transparent_hugepage")
            regression = policy.get("failure_prediction", {}).get("regression_detected")
            if isinstance(sw, int):
                swappiness_values.append(sw)
            if huge:
                hugepage_modes[huge] = hugepage_modes.get(huge, 0) + 1
            if not regression:
                stable_samples += 1
        predicted_swappiness = round(sum(swappiness_values) / len(swappiness_values), 0) if swappiness_values else swappiness.get("swappiness")
        predicted_hugepage_mode = max(hugepage_modes, key=hugepage_modes.get) if hugepage_modes else huge_pages.get("transparent_hugepage")
        return {
            "samples": len(matching),
            "stable_samples": stable_samples,
            "predicted_swappiness": predicted_swappiness,
            "predicted_hugepage_mode": predicted_hugepage_mode,
            "hugepage_mode_counts": hugepage_modes,
            "stability_bias": round(min(0.98, 0.55 + (stable_samples / max(1, len(matching))) * 0.35) if matching else 0.75, 3),
        }

    def _warnings(self, snapshot: dict[str, Any], memory: dict[str, Any], ecc: dict[str, Any], failure_prediction: dict[str, Any], huge_pages: dict[str, Any]) -> list[str]:
        warnings: list[str] = []
        total_mb = self._as_float(memory.get("total_mb")) or 0.0
        available_mb = self._as_float(memory.get("available_mb")) or 0.0
        if total_mb < 8192:
            warnings.append("Low RAM detected; aggressive page-cache growth should be avoided.")
        if available_mb / max(total_mb, 1.0) < 0.1:
            warnings.append("Available memory is low; reclamation pressure is high.")
        if ecc.get("thermal_alert"):
            warnings.append("Memory temperature is high; monitor DIMM thermals and reduce memory pressure.")
        if not ecc.get("supported") and total_mb >= 32768:
            warnings.append("Large memory capacity without ECC was detected; failure prevention should stay conservative.")
        if failure_prediction.get("regression_detected"):
            warnings.append("Memory benchmark has regressed against baseline; tune caches and compression cautiously.")
        if huge_pages.get("transparent_hugepage") == "always" and total_mb < 16384:
            warnings.append("Transparent huge pages are aggressive for small-memory systems and may increase fragmentation.")
        if snapshot.get("inventory", {}).get("cpu", {}).get("topology", {}).get("big_little_hint", {}).get("heterogeneous"):
            warnings.append("Heterogeneous CPU topology detected; NUMA and page allocation should stay workload-aware.")
        return warnings

    def _adaptation_summary(self, memory: dict[str, Any], cpu: dict[str, Any], mode: str, page_cache: dict[str, Any], numa: dict[str, Any], power: dict[str, Any]) -> dict[str, Any]:
        return {
            "mode": mode,
            "total_mb": memory.get("total_mb"),
            "available_mb": memory.get("available_mb"),
            "channels": len(memory.get("channels", []) or []),
            "numa_nodes": len(memory.get("numa_nodes", []) or []),
            "cache_levels": cpu.get("cache_hierarchy", {}).get("levels", []),
            "page_cache_bias": page_cache.get("page_cache_bias"),
            "numa_policy": numa.get("preferred_policy"),
            "power_source": power.get("power_source"),
        }

    def _build_actions(self, policy: MemoryPolicy) -> list[MemoryAction]:
        actions: list[MemoryAction] = []
        sysctl_writes = self._sysctl_writes(policy)
        if sysctl_writes:
            actions.append(
                MemoryAction(
                    name="apply_vm_sysctls",
                    target="vm",
                    strategy="memory-tuning",
                    description="Apply swappiness, cache pressure, and dirty-page ratios for the selected workload.",
                    details={"writes": sysctl_writes},
                )
            )
        hugepage_writes = self._hugepage_writes(policy)
        if hugepage_writes:
            actions.append(
                MemoryAction(
                    name="configure_huge_pages",
                    target="hugepages",
                    strategy="hugepage-auto-configuration",
                    description="Configure transparent huge pages and hugepage counts from hardware size and workload.",
                    details={"writes": hugepage_writes},
                )
            )
        compression_writes = self._compression_writes(policy)
        if compression_writes:
            actions.append(
                MemoryAction(
                    name="configure_compression",
                    target="compression",
                    strategy="memory-compression",
                    description="Enable or tune zswap and zram compression for the current hardware profile.",
                    details={"writes": compression_writes},
                )
            )
        numa_writes = self._numa_writes(policy)
        if numa_writes:
            actions.append(
                MemoryAction(
                    name="configure_numa",
                    target="numa",
                    strategy="numa-balancing",
                    description="Bias NUMA balancing and reclaim behavior to the detected memory layout.",
                    details={"writes": numa_writes},
                )
            )
        if not actions:
            actions.append(
                MemoryAction(
                    name="advisory_only",
                    target="system",
                    strategy="software-fallback",
                    description="No writable memory control surface was detected; retain advisory tuning only.",
                    details={"hotplug_ready": True},
                )
            )
        return actions

    def _apply_actions(self, actions: list[MemoryAction]) -> list[MemoryAction]:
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

    def _persist(self, decision: MemoryDecision) -> None:
        if self.database is None:
            return
        payload = decision.to_dict()
        self.database.save_optimization_profile(f"memory:{decision.policy.mode}", payload)
        self.database.append_history("memory_policy", payload)

    def _memory_summary(self, memory: dict[str, Any], node_profiles: list[MemoryNodeProfile]) -> dict[str, Any]:
        return {
            "total_mb": memory.get("total_mb"),
            "available_mb": memory.get("available_mb"),
            "channels": memory.get("channels", []),
            "ecc": memory.get("ecc", {}),
            "memory_temperature_c": memory.get("memory_temperature_c"),
            "numa_nodes": len(node_profiles),
        }

    def _events(self, snapshot: dict[str, Any], policy: MemoryPolicy, failure_prediction: dict[str, Any]) -> list[str]:
        events: list[str] = []
        if policy.power.get("on_battery"):
            events.append("power-saving-memory-tuning")
        if policy.ecc.get("supported"):
            events.append("ecc-monitoring-enabled")
        if policy.numa.get("balanced"):
            events.append("numa-aware-allocation")
        if failure_prediction.get("regression_detected"):
            events.append("memory-regression-detected")
        if snapshot.get("inventory", {}).get("cpu", {}).get("topology", {}).get("big_little_hint", {}).get("heterogeneous"):
            events.append("heterogeneous-cpu-topology")
        return events

    def _sysctl_writes(self, policy: MemoryPolicy) -> list[dict[str, str]]:
        writes = [
            {"path": "/proc/sys/vm/swappiness", "value": str(policy.swappiness.get("swappiness", 30))},
            {"path": "/proc/sys/vm/vfs_cache_pressure", "value": str(policy.swappiness.get("vfs_cache_pressure", 65))},
            {"path": "/proc/sys/vm/dirty_ratio", "value": str(policy.swappiness.get("dirty_ratio", 15))},
            {"path": "/proc/sys/vm/dirty_background_ratio", "value": str(policy.swappiness.get("dirty_background_ratio", 5))},
        ]
        if policy.numa.get("numa_balancing_enabled"):
            writes.append({"path": "/proc/sys/kernel/numa_balancing", "value": "1"})
        return writes

    def _hugepage_writes(self, policy: MemoryPolicy) -> list[dict[str, str]]:
        writes = []
        thp_enabled = Path("/sys/kernel/mm/transparent_hugepage/enabled")
        thp_defrag = Path("/sys/kernel/mm/transparent_hugepage/defrag")
        if thp_enabled.exists():
            writes.append({"path": str(thp_enabled), "value": policy.huge_pages.get("transparent_hugepage", "madvise")})
        if thp_defrag.exists():
            writes.append({"path": str(thp_defrag), "value": policy.huge_pages.get("defrag", "madvise")})
        nr_hugepages = Path("/proc/sys/vm/nr_hugepages")
        if nr_hugepages.exists():
            writes.append({"path": str(nr_hugepages), "value": str(policy.huge_pages.get("nr_hugepages", 0))})
        return writes

    def _compression_writes(self, policy: MemoryPolicy) -> list[dict[str, str]]:
        writes = []
        zswap_enabled = Path("/sys/module/zswap/parameters/enabled")
        zswap_max_pool = Path("/sys/module/zswap/parameters/max_pool_percent")
        if zswap_enabled.exists():
            writes.append({"path": str(zswap_enabled), "value": "Y" if policy.compression.get("zswap_enabled") else "N"})
        if zswap_max_pool.exists():
            writes.append({"path": str(zswap_max_pool), "value": str(policy.compression.get("zswap_max_pool_percent", 15))})
        return writes

    def _numa_writes(self, policy: MemoryPolicy) -> list[dict[str, str]]:
        writes = []
        numa_balancing = Path("/proc/sys/kernel/numa_balancing")
        if numa_balancing.exists():
            writes.append({"path": str(numa_balancing), "value": "1" if policy.numa.get("numa_balancing_enabled") else "0"})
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
        return False

    def _size_class(self, total_mb: float) -> str:
        if total_mb < 8192:
            return "small"
        if total_mb < 32768:
            return "medium"
        if total_mb < 131072:
            return "large"
        return "extra-large"

    def _ram_pressure(self, total_mb: float, available_mb: float) -> float:
        if total_mb <= 0:
            return 0.0
        return round(max(0.0, min(1.0, 1.0 - (available_mb / total_mb))), 3)

    def _page_cache_bias(self, size_class: str, mode: str, channel_count: int, cache_hierarchy: dict[str, Any]) -> str:
        if mode in {"performance", "compute", "server"}:
            return "aggressive"
        if mode in {"latency", "gaming"}:
            return "low-latency"
        if mode == "battery":
            return "conservative"
        if size_class == "small":
            return "conservative"
        if channel_count > 1 and cache_hierarchy.get("l3_count", 0) > 0:
            return "balanced-high-reuse"
        return "balanced"

    def _cache_hierarchy_utilization(self, cache_hierarchy: dict[str, Any], mode: str) -> str:
        levels = int(cache_hierarchy.get("l3_count", 0) or 0)
        if levels >= 1 and mode in {"performance", "compute", "server"}:
            return "high"
        if levels >= 1:
            return "moderate"
        return "conservative"

    def _sensor_crosscheck(self, sensors: dict[str, Any]) -> bool:
        thermal_zones = sensors.get("thermal_zones", []) or []
        return any(zone.get("temp_c") is not None for zone in thermal_zones)

    def _power_source(self, sensors: dict[str, Any]) -> str:
        power_supplies = sensors.get("power_supplies", []) or []
        for supply in power_supplies:
            if str(supply.get("type", "")).lower() == "battery" and str(supply.get("online", "")).strip() != "1":
                return "battery"
        if any(str(supply.get("type", "")).lower() in {"mains", "usb", "ups"} and str(supply.get("online", "")).strip() == "1" for supply in power_supplies):
            return "ac"
        return "unknown"

    def _cache_affinity(self, cpu: dict[str, Any], node_profiles: list[MemoryNodeProfile]) -> dict[str, Any]:
        cache_levels = cpu.get("cache_hierarchy", {}).get("levels", []) or []
        l3_shared = [level for level in cache_levels if str(level.get("level")) == "3"]
        return {
            "llc_shared": bool(l3_shared),
            "shared_cpu_lists": [level.get("shared_cpu_list") for level in l3_shared if level.get("shared_cpu_list")],
            "preferred_nodes": [profile.node_id for profile in node_profiles if profile.performance_weight >= 1.0],
        }

    def _numa_weight(self, node_id: str, cpu_list: str, core_groups: list[dict[str, Any]], mode: str) -> float:
        cpu_ids = self._parse_cpu_list(cpu_list)
        matching = 0
        for group in core_groups:
            cpu = self._to_int(group.get("cpu"))
            if cpu is not None and cpu in cpu_ids:
                matching += 1
        weight = 1.0 + (matching * 0.1)
        if mode in {"latency", "gaming"} and matching > 0:
            weight += 0.25
        if mode in {"compute", "server"}:
            weight += 0.15
        return round(weight, 3)

    def _memory_node_total(self, meminfo: str) -> float | None:
        for line in meminfo.splitlines():
            if line.startswith("MemTotal:"):
                parts = line.split()
                if len(parts) >= 2 and parts[1].isdigit():
                    return round(int(parts[1]) / 1024, 2)
        return None

    def _node_free_mb(self, meminfo: str) -> float | None:
        for line in meminfo.splitlines():
            if line.startswith("MemFree:"):
                parts = line.split()
                if len(parts) >= 2 and parts[1].isdigit():
                    return round(int(parts[1]) / 1024, 2)
        return None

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

    def _memory_pressure(self, memory: dict[str, Any]) -> float:
        total_mb = self._as_float(memory.get("total_mb")) or 0.0
        available_mb = self._as_float(memory.get("available_mb")) or 0.0
        return self._ram_pressure(total_mb, available_mb)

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


def generate_memory_policy(snapshot: dict[str, Any], mode: str = "balanced") -> dict[str, Any]:
    return MemoryManagementEngine.generate_from_snapshot(snapshot, mode=mode).to_dict()
