from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import re
import subprocess
from pathlib import Path
from typing import Any

from .database import HardwareDatabase
from .utils import command_exists, run_command


@dataclass(slots=True)
class InputDeviceProfile:
    device_id: str
    name: str
    device_type: str
    handlers: list[str] = field(default_factory=list)
    capabilities: dict[str, Any] = field(default_factory=dict)
    latency_ms: float = 0.0
    performance_score: float = 0.0
    distraction_risk: float = 0.0
    hardware_disable_capable: bool = False
    enforcement: str = "software"
    coordination_group: str = "general"
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "device_id": self.device_id,
            "name": self.name,
            "device_type": self.device_type,
            "handlers": self.handlers,
            "capabilities": self.capabilities,
            "latency_ms": self.latency_ms,
            "performance_score": self.performance_score,
            "distraction_risk": self.distraction_risk,
            "hardware_disable_capable": self.hardware_disable_capable,
            "enforcement": self.enforcement,
            "coordination_group": self.coordination_group,
            "notes": self.notes,
        }


@dataclass(slots=True)
class InputAction:
    name: str
    target_device: str
    strategy: str
    description: str
    hardware_path: str | None = None
    software_command: str | None = None
    applied: bool = False
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "target_device": self.target_device,
            "strategy": self.strategy,
            "description": self.description,
            "hardware_path": self.hardware_path,
            "software_command": self.software_command,
            "applied": self.applied,
            "details": self.details,
        }


@dataclass(slots=True)
class InputPolicy:
    mode: str
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    policy_name: str = "adaptive-input-control"
    focus_level: str = "balanced"
    device_profiles: list[InputDeviceProfile] = field(default_factory=list)
    global_rules: dict[str, Any] = field(default_factory=dict)
    coordination: dict[str, Any] = field(default_factory=dict)
    learning: dict[str, Any] = field(default_factory=dict)
    hardware_controls: list[str] = field(default_factory=list)
    fallback_controls: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    profile_targets: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "created_at": self.created_at,
            "policy_name": self.policy_name,
            "focus_level": self.focus_level,
            "device_profiles": [profile.to_dict() for profile in self.device_profiles],
            "global_rules": self.global_rules,
            "coordination": self.coordination,
            "learning": self.learning,
            "hardware_controls": self.hardware_controls,
            "fallback_controls": self.fallback_controls,
            "warnings": self.warnings,
            "profile_targets": self.profile_targets,
            "text": self.to_text(),
        }

    def to_text(self) -> str:
        lines = [
            f"# Input policy: {self.policy_name}",
            f"# mode={self.mode}",
            f"# focus_level={self.focus_level}",
            "",
            "[Global rules]",
        ]
        for key, value in self.global_rules.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Device profiles]")
        for profile in self.device_profiles:
            lines.append(
                f"- {profile.name} ({profile.device_type}): latency={profile.latency_ms}ms, risk={profile.distraction_risk}, enforcement={profile.enforcement}"
            )
        lines.append("")
        lines.append("[Coordination]")
        for key, value in self.coordination.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Hardware controls]")
        lines.extend(f"- {item}" for item in self.hardware_controls)
        lines.append("")
        lines.append("[Fallback controls]")
        lines.extend(f"- {item}" for item in self.fallback_controls)
        if self.warnings:
            lines.append("")
            lines.append("[Warnings]")
            lines.extend(f"- {warning}" for warning in self.warnings)
        return "\n".join(lines).rstrip() + "\n"


@dataclass(slots=True)
class InputDecision:
    policy: InputPolicy
    applied: bool
    dry_run: bool
    actions: list[InputAction] = field(default_factory=list)
    learning: dict[str, Any] = field(default_factory=dict)
    detection_summary: dict[str, Any] = field(default_factory=dict)
    events: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "policy": self.policy.to_dict(),
            "applied": self.applied,
            "dry_run": self.dry_run,
            "actions": [action.to_dict() for action in self.actions],
            "learning": self.learning,
            "detection_summary": self.detection_summary,
            "events": self.events,
        }


class InputControlEngine:
    def __init__(self, database: HardwareDatabase | None, apply_changes: bool = False, dry_run: bool = True) -> None:
        self.database = database
        self.apply_changes = apply_changes
        self.dry_run = dry_run
        self._last_fingerprint: str | None = None

    @classmethod
    def generate_from_snapshot(cls, snapshot: dict[str, Any], mode: str = "focus") -> InputDecision:
        engine = cls(database=None, apply_changes=False, dry_run=True)
        return engine.decide(snapshot, mode=mode)

    def decide(self, snapshot: dict[str, Any], mode: str = "focus") -> InputDecision:
        inventory = snapshot.get("inventory", {})
        peripherals = inventory.get("peripherals", {})
        firmware = inventory.get("firmware", {})
        raw_devices = peripherals.get("input_profiles", []) or peripherals.get("input_devices", [])
        profiles = [self._profile_device(device, mode, firmware) for device in raw_devices]
        policy = self._build_policy(mode, profiles, firmware)
        detection_summary = self._detection_summary(profiles)
        learning = self._learning_summary(mode, profiles)
        actions = self._build_actions(profiles, policy, snapshot)
        events: list[str] = []

        fingerprint = str(snapshot.get("fingerprint") or "")
        if self._last_fingerprint and fingerprint and fingerprint != self._last_fingerprint:
            events.append("hardware-change-detected")
            policy.warnings.append("Hardware fingerprint changed; input policy was re-evaluated.")
        if fingerprint:
            self._last_fingerprint = fingerprint

        applied = False
        if self.apply_changes:
            actions = self._apply_actions(actions)
            applied = any(action.applied for action in actions)

        decision = InputDecision(
            policy=policy,
            applied=applied,
            dry_run=self.dry_run,
            actions=actions,
            learning=learning,
            detection_summary=detection_summary,
            events=events,
        )
        self._persist(decision)
        return decision

    def _profile_device(self, device: dict[str, Any], mode: str, firmware: dict[str, Any]) -> InputDeviceProfile:
        name = str(device.get("name") or device.get("device_name") or "unknown")
        device_type = str(device.get("device_type") or self._classify_device(device))
        handlers = list(device.get("handlers") or self._handlers_from_capabilities(device.get("capabilities", {})))
        hardware_disable_capable = bool(device.get("hardware_disable_capable")) or bool(device.get("sysfs"))
        latency_ms = self._estimate_latency(device_type, device, mode)
        performance_score = round(max(0.0, 100.0 - latency_ms * 3.5), 2)
        distraction_risk = self._distraction_risk(device_type, name, mode)
        enforcement, notes = self._enforcement_for(device_type, hardware_disable_capable, mode, firmware)
        coordination_group = self._coordination_group(device_type)
        notes.extend(self._device_notes(device_type, name, firmware, mode))
        return InputDeviceProfile(
            device_id=self._device_id(device),
            name=name,
            device_type=device_type,
            handlers=handlers,
            capabilities=device.get("capabilities", {}),
            latency_ms=latency_ms,
            performance_score=performance_score,
            distraction_risk=distraction_risk,
            hardware_disable_capable=hardware_disable_capable,
            enforcement=enforcement,
            coordination_group=coordination_group,
            notes=notes,
        )

    def _build_policy(self, mode: str, profiles: list[InputDeviceProfile], firmware: dict[str, Any]) -> InputPolicy:
        has_touch = any(profile.device_type == "touchscreen" for profile in profiles)
        has_controller = any(profile.device_type == "game_controller" for profile in profiles)
        has_tablet = any(profile.device_type == "drawing_tablet" for profile in profiles)
        has_vr = any(profile.device_type == "vr_ar_input" for profile in profiles)
        has_keyboard = any(profile.device_type == "keyboard" for profile in profiles)
        focus_level = self._focus_level(mode, profiles)
        global_rules = {
            "block_shortcuts": mode in {"focus", "productive"},
            "allow_gamepad": mode in {"gaming", "accessibility"},
            "touch_gesture_filter": has_touch,
            "tablet_precision_mode": has_tablet,
            "vr_input_passthrough": has_vr and mode in {"vr", "creative"},
            "keyboard_focus_lock": has_keyboard and mode == "focus",
            "controller_soft_block": has_controller and mode != "gaming",
            "hardware_disable_preferred": bool(firmware.get("secure_boot") or firmware.get("tpm_present")),
        }
        coordination = {
            "primary_group": self._primary_group(profiles),
            "multi_device_coordination": len({profile.device_type for profile in profiles}) > 1,
            "priority_order": self._priority_order(mode, profiles),
            "shared_learning_group": self._shared_learning_group(profiles),
        }
        warnings = []
        if not profiles:
            warnings.append("No input devices were detected; policy defaults to software-only enforcement.")
        if has_touch and mode == "focus":
            warnings.append("Touchscreen input may still produce edge gestures on software-only systems.")
        if has_vr and not firmware.get("secure_boot"):
            warnings.append("VR/AR devices were detected without secure boot; enforcement will be conservative.")
        profile_targets = self._profile_targets(profiles, mode)
        hardware_controls = [
            "sysfs unbind when the device exposes a safe hardware disable path",
            "controller-specific denylist for high-distraction buttons",
            "touchscreen gesture suppression for focus sessions",
        ]
        fallback_controls = [
            "xinput/Wayland compositor disabling when hardware control is unavailable",
            "event-layer filtering when device unbind is unsupported",
            "policy-only advisory mode when no control surface is accessible",
        ]
        return InputPolicy(
            mode=mode,
            focus_level=focus_level,
            device_profiles=profiles,
            global_rules=global_rules,
            coordination=coordination,
            learning=self._learning_summary(mode, profiles),
            hardware_controls=hardware_controls,
            fallback_controls=fallback_controls,
            warnings=warnings,
            profile_targets=profile_targets,
        )

    def _build_actions(self, profiles: list[InputDeviceProfile], policy: InputPolicy, snapshot: dict[str, Any]) -> list[InputAction]:
        actions: list[InputAction] = []
        for profile in profiles:
            strategy = self._strategy_for(profile, policy)
            hardware_path = profile.capabilities.get("sysfs") or profile.capabilities.get("sysfs_path") or None
            software_command = self._software_command_for(profile, policy)
            details = {
                "latency_ms": profile.latency_ms,
                "risk": profile.distraction_risk,
                "mode": policy.mode,
                "hardware_disable_capable": profile.hardware_disable_capable,
            }
            actions.append(
                InputAction(
                    name=f"{profile.device_type}:{profile.device_id}",
                    target_device=profile.name,
                    strategy=strategy,
                    description=self._action_description(profile, policy),
                    hardware_path=hardware_path,
                    software_command=software_command,
                    details=details,
                )
            )
        if not actions:
            actions.append(
                InputAction(
                    name="fallback",
                    target_device="system",
                    strategy="software-only",
                    description="No input devices found; maintain policy state for future hotplug events.",
                    details={"mode": policy.mode, "hotplug_ready": True},
                )
            )
        return actions

    def _apply_actions(self, actions: list[InputAction]) -> list[InputAction]:
        for action in actions:
            if self.dry_run:
                action.applied = False
                action.details["result"] = "dry-run"
                continue
            if action.hardware_path and self._write_unbind(action.hardware_path):
                action.applied = True
                action.details["result"] = "hardware-unbind"
                continue
            if action.software_command and self._apply_software_enforcement(action):
                action.applied = True
                action.details["result"] = "software-filter"
                continue
            action.applied = False
            action.details["result"] = "unapplied"
        return actions

    def _persist(self, decision: InputDecision) -> None:
        if self.database is None:
            return
        payload = decision.to_dict()
        self.database.save_optimization_profile(f"input:{decision.policy.mode}", payload)
        self.database.append_history("input_control", payload)

    def _learning_summary(self, mode: str, profiles: list[InputDeviceProfile]) -> dict[str, Any]:
        if self.database is None:
            return {
                "samples": 0,
                "device_type_averages": {},
                "shared_learning_group": self._shared_learning_group(profiles),
                "stability_bias": 0.75,
            }
        history = self.database.history(limit=120)
        related = [entry for entry in history if entry.get("kind") == "input_control"]
        matching = [entry for entry in related if entry.get("payload", {}).get("policy", {}).get("mode") == mode]
        by_type: dict[str, list[float]] = {}
        for entry in matching:
            for profile in entry.get("payload", {}).get("policy", {}).get("device_profiles", []):
                by_type.setdefault(profile.get("device_type", "unknown"), []).append(float(profile.get("distraction_risk") or 0.0))
        averages = {
            device_type: round(sum(values) / len(values), 3)
            for device_type, values in by_type.items()
            if values
        }
        similarity = self._shared_learning_group(profiles)
        return {
            "samples": len(matching),
            "device_type_averages": averages,
            "shared_learning_group": similarity,
            "stability_bias": round(max(0.05, min(0.95, 1.0 - (sum(averages.values()) / len(averages)) if averages else 0.75)), 3),
        }

    def _detection_summary(self, profiles: list[InputDeviceProfile]) -> dict[str, Any]:
        counts: dict[str, int] = {}
        for profile in profiles:
            counts[profile.device_type] = counts.get(profile.device_type, 0) + 1
        return {
            "device_count": len(profiles),
            "types": counts,
            "hardware_disable_supported": sum(1 for profile in profiles if profile.hardware_disable_capable),
        }

    def _profile_targets(self, profiles: list[InputDeviceProfile], mode: str) -> dict[str, Any]:
        return {
            profile.device_type: {
                "default_action": self._strategy_for(profile, self._build_policy(mode, [profile], {})),
                "focus_mode": mode,
            }
            for profile in profiles
        }

    def _strategy_for(self, profile: InputDeviceProfile, policy: InputPolicy) -> str:
        if profile.device_type == "keyboard":
            return "block-focus-shortcuts" if policy.mode == "focus" else "allow-hotkeys"
        if profile.device_type == "game_controller":
            return "soft-block-controller-buttons" if policy.mode != "gaming" else "allow-controller"
        if profile.device_type == "touchscreen":
            return "gesture-filter"
        if profile.device_type == "drawing_tablet":
            return "pen-priority-with-button-filter"
        if profile.device_type == "vr_ar_input":
            return "immersive-passthrough" if policy.mode in {"vr", "creative"} else "presence-throttle"
        if profile.device_type == "pointer":
            return "pointer-smoothing"
        return "software-only"

    def _software_command_for(self, profile: InputDeviceProfile, policy: InputPolicy) -> str | None:
        if profile.device_type == "keyboard" and policy.mode == "focus":
            return f"filter key bursts for {profile.name}"
        if profile.device_type == "game_controller" and policy.mode != "gaming":
            return f"disable controller hotkeys for {profile.name}"
        if profile.device_type == "touchscreen" and policy.mode == "focus":
            return f"suppress edge gestures for {profile.name}"
        if profile.device_type == "drawing_tablet":
            return f"preserve pen pressure, block pad buttons for {profile.name}"
        if profile.device_type == "vr_ar_input":
            return f"pause high-distraction VR gestures for {profile.name}"
        return None

    def _action_description(self, profile: InputDeviceProfile, policy: InputPolicy) -> str:
        if profile.device_type == "keyboard":
            return "Reduce distraction by blocking focus-breaking shortcuts and repeated modifier bursts."
        if profile.device_type == "game_controller":
            return "Apply controller-specific quiet mode to avoid accidental focus disruption."
        if profile.device_type == "touchscreen":
            return "Filter gesture noise and edge swipes that commonly trigger distractions."
        if profile.device_type == "drawing_tablet":
            return "Keep pen input responsive while suppressing shortcut-heavy tablet buttons."
        if profile.device_type == "vr_ar_input":
            return "Reduce unintentional VR/AR interactions unless the mode explicitly allows immersive input."
        return "Apply conservative input filtering based on detected device characteristics."

    def _device_id(self, device: dict[str, Any]) -> str:
        for key in ("sysfs", "phys", "uniq", "name"):
            value = device.get(key)
            if value:
                return str(value)
        return "unknown-device"

    def _handlers_from_capabilities(self, capabilities: dict[str, Any]) -> list[str]:
        handlers: list[str] = []
        for key, value in capabilities.items():
            if isinstance(value, str) and value:
                handlers.extend(value.split())
        return handlers

    def _classify_device(self, device: dict[str, Any]) -> str:
        name = str(device.get("name") or device.get("device_name") or "").lower()
        handlers = self._handlers_from_capabilities(device.get("capabilities", {}))
        sysfs = str(device.get("sysfs") or "").lower()
        haystack = f"{name} {' '.join(handlers)} {sysfs}"
        if any(token in haystack for token in ("keyboard", "kbd")):
            return "keyboard"
        if any(token in haystack for token in ("touchscreen", "multitouch", "touch")):
            return "touchscreen"
        if any(token in haystack for token in ("gamepad", "joystick", "xbox", "dualshock", "controller")):
            return "game_controller"
        if any(token in haystack for token in ("tablet", "wacom", "huion", "xp-pen", "pen")):
            return "drawing_tablet"
        if any(token in haystack for token in ("vr", "hmd", "vive", "oculus", "quest", "tracking")):
            return "vr_ar_input"
        if any(token in haystack for token in ("mouse", "trackpad", "touchpad", "pointer")):
            return "pointer"
        if any(token in haystack for token in ("scanner", "barcode", "rfid")):
            return "specialized"
        return "unknown"

    def _estimate_latency(self, device_type: str, device: dict[str, Any], mode: str) -> float:
        base = {
            "keyboard": 4.0,
            "pointer": 5.0,
            "game_controller": 8.5,
            "touchscreen": 12.0,
            "drawing_tablet": 6.5,
            "vr_ar_input": 10.5,
            "specialized": 7.0,
            "unknown": 9.0,
        }.get(device_type, 9.0)
        if mode == "gaming" and device_type == "game_controller":
            base -= 1.5
        if mode == "focus" and device_type in {"keyboard", "pointer"}:
            base -= 0.5
        if mode == "creative" and device_type == "drawing_tablet":
            base -= 1.0
        if device.get("handlers") and any(str(handler).startswith("js") for handler in device.get("handlers", [])):
            base += 0.5
        return round(max(1.0, base), 2)

    def _distraction_risk(self, device_type: str, name: str, mode: str) -> float:
        base = {
            "keyboard": 0.35,
            "pointer": 0.2,
            "game_controller": 0.75,
            "touchscreen": 0.7,
            "drawing_tablet": 0.25,
            "vr_ar_input": 0.8,
            "specialized": 0.45,
            "unknown": 0.5,
        }.get(device_type, 0.5)
        if mode == "gaming" and device_type == "game_controller":
            base = 0.2
        if mode == "focus" and device_type in {"keyboard", "touchscreen", "game_controller"}:
            base += 0.15
        if mode == "creative" and device_type == "drawing_tablet":
            base -= 0.1
        if "vr" in name.lower() or "hmd" in name.lower():
            base = max(base, 0.85)
        return round(min(1.0, max(0.0, base)), 3)

    def _enforcement_for(self, device_type: str, hardware_disable_capable: bool, mode: str, firmware: dict[str, Any]) -> tuple[str, list[str]]:
        notes: list[str] = []
        if hardware_disable_capable and mode == "focus":
            return "hardware-disable", ["prefer sysfs or bus-level disable when available"]
        if device_type == "keyboard":
            notes.append("use shortcut filtering when hardware disable is unsafe")
        if device_type == "game_controller":
            notes.append("prefer per-device action filtering over global disable")
        if device_type == "touchscreen":
            notes.append("use gesture suppression with edge protection")
        if device_type == "drawing_tablet":
            notes.append("preserve pen input; block distraction-prone buttons")
        if device_type == "vr_ar_input":
            notes.append("allow passthrough only in immersive modes")
        if firmware.get("secure_boot") and firmware.get("tpm_present"):
            notes.append("can escalate to stronger hardware-backed policy storage")
        return "software", notes

    def _coordination_group(self, device_type: str) -> str:
        if device_type in {"keyboard", "pointer"}:
            return "desk"
        if device_type in {"game_controller", "vr_ar_input"}:
            return "immersive"
        if device_type in {"touchscreen", "drawing_tablet"}:
            return "direct-manipulation"
        return "general"

    def _device_notes(self, device_type: str, name: str, firmware: dict[str, Any], mode: str) -> list[str]:
        notes = []
        if device_type == "touchscreen":
            notes.append("touchscreens can trigger distraction via gesture shortcuts")
        if device_type == "vr_ar_input":
            notes.append("VR/AR devices should share learning with immersive-input peers")
        if device_type == "drawing_tablet":
            notes.append("tablet buttons are filtered more aggressively than pen events")
        if device_type == "game_controller":
            notes.append("game controllers are allowed only under gaming or accessibility modes")
        if firmware.get("secure_boot"):
            notes.append("policy metadata can be sealed when secure boot is available")
        if mode == "focus" and "kbd" in name.lower():
            notes.append("keyboard shortcut blocking is prioritized")
        return notes

    def _focus_level(self, mode: str, profiles: list[InputDeviceProfile]) -> str:
        if mode == "gaming":
            return "lenient"
        if mode == "creative":
            return "balanced"
        if any(profile.device_type == "vr_ar_input" for profile in profiles):
            return "contextual"
        if any(profile.distraction_risk >= 0.7 for profile in profiles):
            return "strict"
        return "balanced"

    def _primary_group(self, profiles: list[InputDeviceProfile]) -> str:
        order = ["keyboard", "pointer", "drawing_tablet", "touchscreen", "game_controller", "vr_ar_input"]
        for item in order:
            if any(profile.device_type == item for profile in profiles):
                return item
        return "general"

    def _priority_order(self, mode: str, profiles: list[InputDeviceProfile]) -> list[str]:
        if mode == "gaming":
            return ["game_controller", "keyboard", "pointer", "touchscreen", "drawing_tablet", "vr_ar_input"]
        if mode == "creative":
            return ["drawing_tablet", "keyboard", "pointer", "touchscreen", "vr_ar_input", "game_controller"]
        if mode == "focus":
            return ["keyboard", "pointer", "drawing_tablet", "touchscreen", "game_controller", "vr_ar_input"]
        return [profile.device_type for profile in profiles]

    def _shared_learning_group(self, profiles: list[InputDeviceProfile]) -> str:
        types = {profile.device_type for profile in profiles}
        if "vr_ar_input" in types:
            return "immersive-input"
        if "drawing_tablet" in types:
            return "creative-input"
        if "game_controller" in types:
            return "controller-class"
        if "touchscreen" in types:
            return "touch-ecosystem"
        if "keyboard" in types:
            return "text-input"
        return "generic-input"

    def _write_unbind(self, sysfs_path: str) -> bool:
        candidates = [
            Path(sysfs_path) / "driver" / "unbind",
            Path(sysfs_path).parent / "driver" / "unbind",
        ]
        for candidate in candidates:
            try:
                if candidate.exists():
                    candidate.write_text(sysfs_path, encoding="utf-8")
                    return True
            except OSError:
                continue
        return False

    def _apply_software_enforcement(self, action: InputAction) -> bool:
        if not command_exists("xinput"):
            return False
        listing = run_command("xinput", "list")
        if not listing:
            return False
        target_name = action.target_device.lower()
        for line in listing.splitlines():
            if target_name not in line.lower():
                continue
            match = re.search(r"id=(\d+)", line)
            if not match:
                continue
            device_id = match.group(1)
            result = subprocess.run(["xinput", "disable", device_id], check=False, capture_output=True, text=True)
            return result.returncode == 0
        return False


def input_policy_to_json(decision: InputDecision) -> str:
    import json

    return json.dumps(decision.to_dict(), indent=2, sort_keys=True)
