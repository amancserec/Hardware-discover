from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import subprocess

from .database import HardwareDatabase
from .utils import command_exists


@dataclass(slots=True)
class TimerSourceProfile:
    source_id: str
    name: str
    source_type: str
    precision_ns: int
    power_cost: float
    reliability: float
    fallback_to: str | None = None
    architecture_hint: str = "generic"
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "name": self.name,
            "source_type": self.source_type,
            "precision_ns": self.precision_ns,
            "power_cost": self.power_cost,
            "reliability": self.reliability,
            "fallback_to": self.fallback_to,
            "architecture_hint": self.architecture_hint,
            "notes": self.notes,
        }


@dataclass(slots=True)
class TimeAction:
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
class TimePolicy:
    mode: str
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    policy_name: str = "hardware-accelerated-time-management"
    selected_timer: dict[str, Any] = field(default_factory=dict)
    fallback_timers: list[dict[str, Any]] = field(default_factory=list)
    schedule: dict[str, Any] = field(default_factory=dict)
    hardware_feedback: dict[str, Any] = field(default_factory=dict)
    enforcement: dict[str, Any] = field(default_factory=dict)
    learning: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    adaptation: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "created_at": self.created_at,
            "policy_name": self.policy_name,
            "selected_timer": self.selected_timer,
            "fallback_timers": self.fallback_timers,
            "schedule": self.schedule,
            "hardware_feedback": self.hardware_feedback,
            "enforcement": self.enforcement,
            "learning": self.learning,
            "warnings": self.warnings,
            "adaptation": self.adaptation,
            "text": self.to_text(),
        }

    def to_text(self) -> str:
        lines = [
            f"# Time policy: {self.policy_name}",
            f"# mode={self.mode}",
            "",
            "[Selected timer]",
        ]
        for key, value in self.selected_timer.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Fallback timers]")
        for timer in self.fallback_timers:
            lines.append(f"- {timer.get('name', 'unknown')} ({timer.get('source_type', 'unknown')}): {timer.get('precision_ns')} ns")
        lines.append("")
        lines.append("[Schedule]")
        for key, value in self.schedule.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Hardware feedback]")
        for key, value in self.hardware_feedback.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Enforcement]")
        for key, value in self.enforcement.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Learning]")
        for key, value in self.learning.items():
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
class TimeDecision:
    policy: TimePolicy
    applied: bool
    dry_run: bool
    actions: list[TimeAction] = field(default_factory=list)
    learning: dict[str, Any] = field(default_factory=dict)
    timer_summary: dict[str, Any] = field(default_factory=dict)
    feedback: dict[str, Any] = field(default_factory=dict)
    events: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "policy": self.policy.to_dict(),
            "applied": self.applied,
            "dry_run": self.dry_run,
            "actions": [action.to_dict() for action in self.actions],
            "learning": self.learning,
            "timer_summary": self.timer_summary,
            "feedback": self.feedback,
            "events": self.events,
        }


class TimeManagementEngine:
    def __init__(self, database: HardwareDatabase | None, apply_changes: bool = False, dry_run: bool = True) -> None:
        self.database = database
        self.apply_changes = apply_changes
        self.dry_run = dry_run
        self._last_fingerprint: str | None = None

    @classmethod
    def generate_from_snapshot(cls, snapshot: dict[str, Any], mode: str = "focus") -> TimeDecision:
        engine = cls(database=None, apply_changes=False, dry_run=True)
        return engine.decide(snapshot, mode=mode)

    def decide(self, snapshot: dict[str, Any], mode: str = "focus") -> TimeDecision:
        inventory = snapshot.get("inventory", {})
        cpu = inventory.get("cpu", {})
        sensors = inventory.get("sensors", {})
        firmware = inventory.get("firmware", {})
        timers = inventory.get("timers", {})
        profiles = self._timer_sources(timers, cpu, firmware)
        selected = self._select_timer_source(profiles, cpu, sensors, mode)
        schedule = self._build_schedule(mode, snapshot, selected)
        feedback = self._hardware_feedback(snapshot, schedule, selected)
        adaptation = self._adaptation_summary(snapshot, schedule, selected)
        policy = TimePolicy(
            mode=mode,
            selected_timer=selected.to_dict(),
            fallback_timers=[profile.to_dict() for profile in profiles if profile.source_id != selected.source_id],
            schedule=schedule,
            hardware_feedback=feedback,
            enforcement=self._enforcement_profile(mode, selected, snapshot),
            learning=self._learning_summary(mode, profiles, selected),
            warnings=self._warnings(snapshot, profiles, selected, feedback),
            adaptation=adaptation,
        )
        timer_summary = self._timer_summary(profiles, selected)
        actions = self._build_actions(policy, snapshot, selected)
        events = self._events(snapshot, selected, feedback)

        fingerprint = str(snapshot.get("fingerprint") or "")
        if self._last_fingerprint and fingerprint and fingerprint != self._last_fingerprint:
            events.append("hardware-change-detected")
            policy.warnings.append("Hardware fingerprint changed; timer policy was re-evaluated.")
        if fingerprint:
            self._last_fingerprint = fingerprint

        applied = False
        if self.apply_changes:
            actions = self._apply_actions(actions)
            applied = any(action.applied for action in actions)

        decision = TimeDecision(
            policy=policy,
            applied=applied,
            dry_run=self.dry_run,
            actions=actions,
            learning=policy.learning,
            timer_summary=timer_summary,
            feedback=feedback,
            events=events,
        )
        self._persist(decision)
        return decision

    def _timer_sources(self, timers: dict[str, Any], cpu: dict[str, Any], firmware: dict[str, Any]) -> list[TimerSourceProfile]:
        clocksource = timers.get("clocksource", {})
        current = str(clocksource.get("current") or "")
        available = [str(source) for source in clocksource.get("available", []) if source]
        arch = str(timers.get("architecture_hint") or cpu.get("architecture") or "generic").lower()
        sources: list[str] = []

        def add_source(source: str) -> None:
            if source and source not in sources:
                sources.append(source)

        for source in available:
            add_source(source)
        for source in (current, "tsc", "arch_sys_counter", "hpet", "acpi_pm", "riscv_timer", "jiffies"):
            add_source(source)

        profiles: list[TimerSourceProfile] = []
        for source in sources:
            profiles.append(self._profile_timer_source(source, current, arch, cpu, firmware, clocksource))
        if not profiles:
            profiles.append(
                TimerSourceProfile(
                    source_id="jiffies",
                    name="jiffies",
                    source_type="fallback",
                    precision_ns=1_000_000,
                    power_cost=0.2,
                    reliability=0.35,
                    architecture_hint=arch,
                    notes=["No hardware clocksource was detected."],
                )
            )
        return profiles

    def _profile_timer_source(
        self,
        source: str,
        current: str,
        arch: str,
        cpu: dict[str, Any],
        firmware: dict[str, Any],
        clocksource: dict[str, Any],
    ) -> TimerSourceProfile:
        normalized = source.lower()
        architecture_hint = arch
        precision_ns = 250
        power_cost = 1.5
        reliability = 0.75
        fallback_to: str | None = None
        notes: list[str] = []

        if normalized == "tsc":
            precision_ns = 20
            power_cost = 1.0
            reliability = 0.95 if any(flag in cpu.get("flags", []) for flag in ("constant_tsc", "nonstop_tsc")) else 0.78
            fallback_to = "hpet" if clocksource.get("hpet_device_present") else "acpi_pm"
            notes.append("Low-overhead timer preferred on x86-family systems.")
        elif normalized == "hpet":
            precision_ns = 50
            power_cost = 2.8
            reliability = 0.92
            fallback_to = "acpi_pm"
            notes.append("High precision with higher power cost.")
        elif normalized in {"acpi_pm", "acpi_pm_timer"}:
            precision_ns = 120
            power_cost = 1.9
            reliability = 0.86
            fallback_to = "jiffies"
            notes.append("Power-stable fallback for compatibility systems.")
        elif normalized in {"arch_sys_counter", "arch_timer"}:
            precision_ns = 25
            power_cost = 1.1
            reliability = 0.96
            fallback_to = "acpi_pm"
            notes.append("Architected timer is preferred on arm64-class hardware.")
        elif normalized == "riscv_timer":
            precision_ns = 30
            power_cost = 1.15
            reliability = 0.94
            fallback_to = "jiffies"
            notes.append("RISC-V timer source selected for arch-native timing.")
        else:
            precision_ns = 1_000_000
            power_cost = 0.2
            reliability = 0.4
            fallback_to = "acpi_pm"
            notes.append("Software fallback timer with reduced precision.")

        if normalized == current:
            notes.append("Current clocksource is already active.")
            reliability = min(0.99, reliability + 0.02)
        if arch.startswith("x86") and normalized == "tsc":
            notes.append("x86 timer optimization path enabled.")
        if arch.startswith("arm") and normalized in {"arch_sys_counter", "arch_timer"}:
            notes.append("ARM architected timer path enabled.")
        if arch.startswith("riscv") and normalized == "riscv_timer":
            notes.append("RISC-V timer optimization path enabled.")
        if firmware.get("secure_boot"):
            notes.append("Secure boot is enabled; timer fallback changes should remain auditable.")

        return TimerSourceProfile(
            source_id=normalized,
            name=source,
            source_type="hardware" if normalized in {"tsc", "hpet", "acpi_pm", "arch_sys_counter", "riscv_timer"} else "fallback",
            precision_ns=precision_ns,
            power_cost=power_cost,
            reliability=reliability,
            fallback_to=fallback_to,
            architecture_hint=architecture_hint,
            notes=notes,
        )

    def _select_timer_source(
        self,
        profiles: list[TimerSourceProfile],
        cpu: dict[str, Any],
        sensors: dict[str, Any],
        mode: str,
    ) -> TimerSourceProfile:
        architecture = str(cpu.get("architecture") or "generic").lower()
        battery_mode = self._on_battery(sensors)
        best_profile = profiles[0]
        best_score = float("-inf")
        for profile in profiles:
            score = profile.reliability * 100.0
            score += max(0.0, 60.0 - (profile.precision_ns / 5.0))
            score -= profile.power_cost * (8.0 if battery_mode else 2.0)
            if profile.name == cpu.get("performance_states", {}).get("policies", [{}])[0].get("scaling_governor"):
                score += 3.0
            if profile.source_id == "tsc" and architecture.startswith("x86"):
                score += 10.0
            if profile.source_id in {"arch_sys_counter", "arch_timer"} and architecture.startswith("arm"):
                score += 10.0
            if profile.source_id == "riscv_timer" and architecture.startswith("riscv"):
                score += 10.0
            if mode in {"battery", "power-save"}:
                score -= profile.power_cost * 4.0
            if mode in {"compute", "gaming"}:
                score += max(0.0, 40.0 - profile.precision_ns / 4.0)
            if profile.name == str(cpu.get("performance_states", {}).get("policies", [{}])[0].get("scaling_governor") or ""):
                score += 2.0
            if score > best_score:
                best_score = score
                best_profile = profile
        return best_profile

    def _build_schedule(self, mode: str, snapshot: dict[str, Any], selected: TimerSourceProfile) -> dict[str, Any]:
        inventory = snapshot.get("inventory", {})
        cpu = inventory.get("cpu", {})
        gpu = inventory.get("gpu", {})
        peripherals = inventory.get("peripherals", {})
        sensors = inventory.get("sensors", {})
        health = snapshot.get("health", {})

        base = {
            "focus_minutes": 50,
            "short_break_minutes": 10,
            "long_break_minutes": 30,
            "check_interval_seconds": 30,
            "pause_threshold_minutes": 5,
            "display_cue_seconds": 12,
        }
        mode_adjustments = {
            "focus": {"focus_minutes": 50, "short_break_minutes": 10, "check_interval_seconds": 20},
            "battery": {"focus_minutes": 40, "short_break_minutes": 12, "long_break_minutes": 35, "check_interval_seconds": 45},
            "gaming": {"focus_minutes": 70, "short_break_minutes": 8, "check_interval_seconds": 25},
            "compute": {"focus_minutes": 90, "short_break_minutes": 15, "check_interval_seconds": 20},
            "meeting": {"focus_minutes": 55, "short_break_minutes": 5, "check_interval_seconds": 15},
        }
        base.update(mode_adjustments.get(mode, {}))

        monitor_count = self._monitor_count(peripherals, gpu)
        performance_ratio = self._performance_ratio(cpu)
        thermal = self._max_temperature(sensors, health)
        battery = self._battery_summary(sensors)
        on_battery = battery.get("on_battery", False)

        if monitor_count > 1:
            base["focus_minutes"] = max(25, base["focus_minutes"] - min(monitor_count - 1, 3) * 4)
            base["check_interval_seconds"] = max(10, base["check_interval_seconds"] - min(monitor_count - 1, 3) * 3)
        if performance_ratio is not None:
            if performance_ratio >= 0.85:
                base["focus_minutes"] += 5
            elif performance_ratio <= 0.45:
                base["focus_minutes"] = max(20, base["focus_minutes"] - 5)
                base["short_break_minutes"] += 2
        if on_battery or mode == "battery":
            base["focus_minutes"] = max(20, base["focus_minutes"] - 5)
            base["short_break_minutes"] += 3
            base["long_break_minutes"] += 5
        if isinstance(thermal, (int, float)) and thermal >= 80:
            base["focus_minutes"] = max(15, base["focus_minutes"] - 10)
            base["short_break_minutes"] += 5
            base["display_cue_seconds"] = max(6, base["display_cue_seconds"] - 4)
        if selected.source_id in {"hpet", "tsc"}:
            base["check_interval_seconds"] = max(10, base["check_interval_seconds"] - 5)
        if selected.source_id in {"acpi_pm", "jiffies"}:
            base["check_interval_seconds"] += 10

        return {
            **base,
            "multi_monitor_count": monitor_count,
            "power_source": battery.get("power_source", "unknown"),
            "battery_percent": battery.get("percent"),
            "thermal_celsius": thermal,
            "timer_precision_ns": selected.precision_ns,
            "timer_power_cost": selected.power_cost,
            "cpu_governors": cpu.get("performance_states", {}).get("current_governors", []),
        }

    def _hardware_feedback(self, snapshot: dict[str, Any], schedule: dict[str, Any], selected: TimerSourceProfile) -> dict[str, Any]:
        inventory = snapshot.get("inventory", {})
        sensors = inventory.get("sensors", {})
        health = snapshot.get("health", {})
        battery = self._battery_summary(sensors)
        thermal = self._max_temperature(sensors, health)
        load_average = health.get("load_average", [0.0, 0.0, 0.0])
        pressure = health.get("pressure", {})
        recommendations: list[str] = []
        if isinstance(thermal, (int, float)) and thermal >= 85:
            recommendations.append("Take an immediate break; thermal headroom is low.")
        elif isinstance(thermal, (int, float)) and thermal >= 75:
            recommendations.append("Use shorter focus blocks until temperatures settle.")
        if battery.get("on_battery"):
            if battery.get("percent") is not None and battery["percent"] <= 30:
                recommendations.append("Plug in soon to preserve timer precision and extend battery life.")
            else:
                recommendations.append("Use the battery profile to reduce display and lock overhead.")
        if load_average and load_average[0] > max(1.0, len(inventory.get("cpu", {}).get("flags", [])) / 8):
            recommendations.append("System load is high; favor longer breaks and shorter focus windows.")
        if pressure.get("cpu"):
            recommendations.append("CPU pressure is present; pause background tasks before the next block.")
        if schedule.get("multi_monitor_count", 0) > 1:
            recommendations.append("Multi-monitor setups benefit from a wider visual cue and shorter lock delay.")
        if selected.source_id in {"acpi_pm", "jiffies"}:
            recommendations.append("Fallback timer active; precision-sensitive sessions may need looser intervals.")
        return {
            "recommendations": recommendations,
            "load_average": load_average,
            "pressure": pressure,
            "thermal_celsius": thermal,
            "battery": battery,
            "selected_timer": selected.name,
        }

    def _enforcement_profile(self, mode: str, selected: TimerSourceProfile, snapshot: dict[str, Any]) -> dict[str, Any]:
        inventory = snapshot.get("inventory", {})
        peripherals = inventory.get("peripherals", {})
        monitor_count = self._monitor_count(peripherals, inventory.get("gpu", {}))
        return {
            "hardware_pause": mode in {"focus", "battery", "meeting"},
            "gpu_locked_overlay": monitor_count > 1 or mode in {"focus", "battery"},
            "display_controller_cues": True,
            "audio_hardware_cues": mode in {"focus", "meeting"},
            "selected_timer": selected.name,
            "monitor_count": monitor_count,
        }

    def _build_actions(self, policy: TimePolicy, snapshot: dict[str, Any], selected: TimerSourceProfile) -> list[TimeAction]:
        actions: list[TimeAction] = []
        if policy.enforcement.get("hardware_pause"):
            actions.append(
                TimeAction(
                    name="pause_media_and_background_tasks",
                    target="applications",
                    strategy="hardware-assisted-pause",
                    description="Pause active media and background distractions at the start of a focus block.",
                    command=self._pause_command(),
                    details={"mode": policy.mode, "timer": selected.name},
                )
            )
        if policy.enforcement.get("gpu_locked_overlay"):
            actions.append(
                TimeAction(
                    name="lock_interface",
                    target="display-stack",
                    strategy="gpu-accelerated-lock",
                    description="Lock or dim the interface with compositor or display-manager support.",
                    command=self._lock_command(),
                    details={"monitor_count": policy.schedule.get("multi_monitor_count", 1)},
                )
            )
        if policy.enforcement.get("display_controller_cues"):
            actions.append(
                TimeAction(
                    name="display_focus_cue",
                    target="display-controller",
                    strategy="backlight-or-compositor-cue",
                    description="Use display hardware to surface focus and break cues.",
                    command=self._display_command(policy),
                    hardware_path=self._backlight_path(),
                    details={"seconds": policy.schedule.get("display_cue_seconds", 12)},
                )
            )
        if policy.enforcement.get("audio_hardware_cues"):
            actions.append(
                TimeAction(
                    name="audio_focus_cue",
                    target="audio-stack",
                    strategy="playback-cue",
                    description="Play a short hardware-routed cue at the start of a block or break.",
                    command=self._audio_command(),
                    details={"power_source": policy.schedule.get("power_source", "unknown")},
                )
            )
        if not actions:
            actions.append(
                TimeAction(
                    name="policy-only",
                    target="system",
                    strategy="advisory",
                    description="No supported control surfaces were detected; maintain advisory scheduling only.",
                    details={"hotplug_ready": True},
                )
            )
        return actions

    def _apply_actions(self, actions: list[TimeAction]) -> list[TimeAction]:
        for action in actions:
            if self.dry_run:
                action.applied = False
                action.details["result"] = "dry-run"
                continue
            if action.hardware_path and self._dim_backlight(action.hardware_path):
                action.applied = True
                action.details["result"] = "display-backlight"
                continue
            if action.command and self._run_argv(action.command.split()):
                action.applied = True
                action.details["result"] = "command-executed"
                continue
            action.applied = False
            action.details["result"] = "unapplied"
        return actions

    def _persist(self, decision: TimeDecision) -> None:
        if self.database is None:
            return
        payload = decision.to_dict()
        self.database.save_optimization_profile(f"time:{decision.policy.mode}", payload)
        self.database.append_history("time_control", payload)

    def _learning_summary(self, mode: str, profiles: list[TimerSourceProfile], selected: TimerSourceProfile) -> dict[str, Any]:
        if self.database is None:
            return {
                "samples": 0,
                "selected_timer": selected.name,
                "timer_candidates": [profile.name for profile in profiles],
                "stability_bias": 0.7,
            }
        history = self.database.history(limit=120)
        related = [entry for entry in history if entry.get("kind") == "time_control"]
        matching = [entry for entry in related if entry.get("payload", {}).get("policy", {}).get("mode") == mode]
        selected_names = [entry.get("payload", {}).get("policy", {}).get("selected_timer", {}).get("name") for entry in matching]
        timer_counts: dict[str, int] = {}
        for name in selected_names:
            if name:
                timer_counts[name] = timer_counts.get(name, 0) + 1
        stability_bias = 0.7
        if timer_counts:
            stability_bias = round(min(0.95, 0.5 + max(timer_counts.values()) / max(1, len(matching) * 2)), 3)
        return {
            "samples": len(matching),
            "selected_timer": selected.name,
            "timer_counts": timer_counts,
            "stability_bias": stability_bias,
        }

    def _warnings(
        self,
        snapshot: dict[str, Any],
        profiles: list[TimerSourceProfile],
        selected: TimerSourceProfile,
        feedback: dict[str, Any],
    ) -> list[str]:
        warnings: list[str] = []
        if not profiles:
            warnings.append("No timer sources were detected; falling back to software timing.")
        if selected.source_id in {"acpi_pm", "jiffies"}:
            warnings.append("Fallback timer precision is lower than hardware timer sources.")
        if feedback.get("battery", {}).get("on_battery") and feedback.get("battery", {}).get("percent") is not None and feedback["battery"]["percent"] <= 20:
            warnings.append("Battery level is low; prefer shorter sessions and reduce visual effects.")
        if isinstance(feedback.get("thermal_celsius"), (int, float)) and feedback["thermal_celsius"] >= 85:
            warnings.append("Thermal conditions are hot enough to shorten the next focus block.")
        if not snapshot.get("inventory", {}).get("peripherals", {}).get("displays"):
            warnings.append("No explicit display data was found; display cue behavior will be conservative.")
        return warnings

    def _adaptation_summary(self, snapshot: dict[str, Any], schedule: dict[str, Any], selected: TimerSourceProfile) -> dict[str, Any]:
        cpu = snapshot.get("inventory", {}).get("cpu", {})
        timers = snapshot.get("inventory", {}).get("timers", {})
        battery = self._battery_summary(snapshot.get("inventory", {}).get("sensors", {}))
        return {
            "architecture": cpu.get("architecture"),
            "clocksource_current": timers.get("clocksource", {}).get("current"),
            "clocksource_fallbacks": timers.get("fallback_chain", []),
            "selected_timer": selected.name,
            "battery_mode": battery.get("on_battery", False),
            "multi_monitor_count": schedule.get("multi_monitor_count", 0),
            "cpu_governors": cpu.get("performance_states", {}).get("current_governors", []),
        }

    def _events(self, snapshot: dict[str, Any], selected: TimerSourceProfile, feedback: dict[str, Any]) -> list[str]:
        events: list[str] = []
        if self._on_battery(snapshot.get("inventory", {}).get("sensors", {})):
            events.append("battery-aware-scheduling")
        if selected.source_id in {"tsc", "arch_sys_counter", "riscv_timer"}:
            events.append("hardware-timer-selected")
        if feedback.get("recommendations"):
            events.append("hardware-feedback-available")
        return events

    def _timer_summary(self, profiles: list[TimerSourceProfile], selected: TimerSourceProfile) -> dict[str, Any]:
        return {
            "selected": selected.name,
            "source_type": selected.source_type,
            "precision_ns": selected.precision_ns,
            "power_cost": selected.power_cost,
            "reliability": selected.reliability,
            "available_sources": [profile.name for profile in profiles],
        }

    def _run_argv(self, argv: list[str]) -> bool:
        if not argv or not command_exists(argv[0]):
            return False
        try:
            completed = subprocess.run(argv, check=False, capture_output=True, text=True, timeout=12.0)
        except (OSError, subprocess.TimeoutExpired):
            return False
        return completed.returncode == 0

    def _pause_command(self) -> str | None:
        if command_exists("playerctl"):
            return "playerctl pause"
        if command_exists("systemctl"):
            return "systemctl --user stop pulseaudio.service"
        return None

    def _lock_command(self) -> str | None:
        candidates = [
            ["loginctl", "lock-session"],
            ["gnome-screensaver-command", "--lock"],
            ["swaylock"],
            ["xdg-screensaver", "lock"],
        ]
        for candidate in candidates:
            if command_exists(candidate[0]):
                return " ".join(candidate)
        return None

    def _display_command(self, policy: TimePolicy) -> str | None:
        if command_exists("brightnessctl"):
            percent = 45 if policy.mode in {"battery", "focus"} else 65
            return f"brightnessctl set {percent}%"
        if command_exists("xset"):
            return "xset dpms force off"
        return None

    def _audio_command(self) -> str | None:
        sound_file = self._focus_sound_file()
        if sound_file and command_exists("paplay"):
            return f"paplay {sound_file}"
        if sound_file and command_exists("aplay"):
            return f"aplay {sound_file}"
        if command_exists("pactl"):
            return "pactl set-sink-mute @DEFAULT_SINK@ false"
        return None

    def _focus_sound_file(self) -> str | None:
        candidates = [
            Path("/usr/share/sounds/freedesktop/stereo/bell.oga"),
            Path("/usr/share/sounds/freedesktop/stereo/message.oga"),
            Path("/usr/share/sounds/ubuntu/stereo/phone-incoming-call.ogg"),
        ]
        for candidate in candidates:
            if candidate.exists():
                return str(candidate)
        return None

    def _backlight_path(self) -> str | None:
        backlight_root = Path("/sys/class/backlight")
        if not backlight_root.exists():
            return None
        for device in sorted(backlight_root.iterdir()):
            brightness = device / "brightness"
            if brightness.exists():
                return str(device)
        return None

    def _dim_backlight(self, backlight_device: str) -> bool:
        device = Path(backlight_device)
        brightness_path = device / "brightness"
        max_brightness_path = device / "max_brightness"
        if not brightness_path.exists() or not max_brightness_path.exists():
            return False
        try:
            max_value = int(max_brightness_path.read_text(encoding="utf-8", errors="replace").strip() or "0")
            if max_value <= 0:
                return False
            target_value = max(1, int(max_value * 0.45))
            brightness_path.write_text(str(target_value), encoding="utf-8")
            return True
        except (OSError, ValueError):
            return False

    def _monitor_count(self, peripherals: dict[str, Any], gpu: dict[str, Any]) -> int:
        displays = peripherals.get("displays", []) or []
        gpu_outputs = gpu.get("display_outputs", []) or []
        count = len(displays) + len(gpu_outputs)
        return max(1, count)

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
        return sum(ratios) / len(ratios)

    def _max_temperature(self, sensors: dict[str, Any], health: dict[str, Any]) -> float | None:
        thermal_zones = sensors.get("thermal_zones", []) or []
        temperatures = [zone.get("temp_c") for zone in thermal_zones if isinstance(zone.get("temp_c"), (int, float))]
        if temperatures:
            return max(temperatures)
        value = health.get("max_temperature_c")
        return value if isinstance(value, (int, float)) else None

    def _battery_summary(self, sensors: dict[str, Any]) -> dict[str, Any]:
        power_supplies = sensors.get("power_supplies", []) or []
        battery_entries = [entry for entry in power_supplies if str(entry.get("type", "")).lower() == "battery"]
        ac_entries = [entry for entry in power_supplies if str(entry.get("type", "")).lower() in {"mains", "ups", "usb"}]
        battery = battery_entries[0] if battery_entries else {}
        percent = self._as_float(battery.get("capacity"))
        online = any(str(entry.get("online", "")).strip() == "1" for entry in ac_entries)
        return {
            "present": bool(battery_entries),
            "on_battery": bool(battery_entries) and not online,
            "percent": percent,
            "power_source": "battery" if battery_entries and not online else ("ac" if online else "unknown"),
        }

    def _on_battery(self, sensors: dict[str, Any]) -> bool:
        return bool(self._battery_summary(sensors).get("on_battery"))

    def _as_float(self, value: Any) -> float | None:
        if value in {None, ""}:
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None


def generate_time_policy(snapshot: dict[str, Any], mode: str = "focus") -> dict[str, Any]:
    return TimeManagementEngine.generate_from_snapshot(snapshot, mode=mode).to_dict()
