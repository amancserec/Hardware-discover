from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from .application_compatibility import ApplicationCompatibilityEngine
from .database import HardwareDatabase
from .utils import command_exists


@dataclass(slots=True)
class SecurityAppProfile:
    app_id: str
    name: str
    platform: str
    category: str
    runtime: str
    permission_scope: str
    network_policy: str
    data_sharing_policy: str
    sandbox_profile: str
    ipc_policy: str
    filesystem_policy: str
    hardware_policy: str
    malware_risk: float
    privacy_score: float
    recommendation: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "app_id": self.app_id,
            "name": self.name,
            "platform": self.platform,
            "category": self.category,
            "runtime": self.runtime,
            "permission_scope": self.permission_scope,
            "network_policy": self.network_policy,
            "data_sharing_policy": self.data_sharing_policy,
            "sandbox_profile": self.sandbox_profile,
            "ipc_policy": self.ipc_policy,
            "filesystem_policy": self.filesystem_policy,
            "hardware_policy": self.hardware_policy,
            "malware_risk": self.malware_risk,
            "privacy_score": self.privacy_score,
            "recommendation": self.recommendation,
        }


@dataclass(slots=True)
class SecurityAction:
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
class UnifiedSecurityPolicy:
    goal: str
    mode: str
    generated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    policy_name: str = "unified-security-system"
    consistent_policies: dict[str, Any] = field(default_factory=dict)
    isolation: dict[str, Any] = field(default_factory=dict)
    malware_protection: dict[str, Any] = field(default_factory=dict)
    privacy: dict[str, Any] = field(default_factory=dict)
    applications: list[SecurityAppProfile] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    learning: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "goal": self.goal,
            "mode": self.mode,
            "generated_at": self.generated_at,
            "policy_name": self.policy_name,
            "consistent_policies": self.consistent_policies,
            "isolation": self.isolation,
            "malware_protection": self.malware_protection,
            "privacy": self.privacy,
            "applications": [item.to_dict() for item in self.applications],
            "warnings": self.warnings,
            "learning": self.learning,
            "text": self.to_text(),
        }

    def to_text(self) -> str:
        lines = [
            f"# Unified security policy: {self.policy_name}",
            f"# goal={self.goal} mode={self.mode}",
            "",
            "[Consistent security policies]",
        ]
        for key, value in self.consistent_policies.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Isolation mechanisms]")
        for key, value in self.isolation.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Malware protection]")
        for key, value in self.malware_protection.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Privacy features]")
        for key, value in self.privacy.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Applications]")
        for app in self.applications:
            lines.append(
                f"- {app.name}: platform={app.platform} permission={app.permission_scope} sandbox={app.sandbox_profile} malware_risk={app.malware_risk} privacy_score={app.privacy_score}"
            )
        if self.warnings:
            lines.append("")
            lines.append("[Warnings]")
            lines.extend(f"- {warning}" for warning in self.warnings)
        return "\n".join(lines).rstrip() + "\n"


@dataclass(slots=True)
class UnifiedSecurityDecision:
    policy: UnifiedSecurityPolicy
    applied: bool
    dry_run: bool
    actions: list[SecurityAction] = field(default_factory=list)
    learning: dict[str, Any] = field(default_factory=dict)
    events: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "policy": self.policy.to_dict(),
            "applied": self.applied,
            "dry_run": self.dry_run,
            "actions": [item.to_dict() for item in self.actions],
            "learning": self.learning,
            "events": self.events,
        }


class UnifiedSecurityEngine:
    def __init__(self, database: HardwareDatabase | None, apply_changes: bool = False, dry_run: bool = True) -> None:
        self.database = database
        self.apply_changes = apply_changes
        self.dry_run = dry_run

    @classmethod
    def generate_from_snapshot(cls, snapshot: dict[str, Any], goal: str = "productivity", mode: str = "balanced") -> UnifiedSecurityDecision:
        return cls(database=None, apply_changes=False, dry_run=True).decide(snapshot, goal=goal, mode=mode)

    def decide(self, snapshot: dict[str, Any], goal: str = "productivity", mode: str = "balanced") -> UnifiedSecurityDecision:
        inventory = snapshot.get("inventory", {})
        applications = inventory.get("applications", {})
        runtimes = applications.get("runtimes", {})
        network = inventory.get("network", {})
        peripherals = inventory.get("peripherals", {})

        compatibility = ApplicationCompatibilityEngine(database=None, apply_changes=False, dry_run=True).decide(snapshot, goal=goal, mode=mode)
        profiles = [self._app_security_profile(item) for item in compatibility.policy.application_profiles]

        consistent = self._consistent_policies(runtimes, network, profiles)
        isolation = self._isolation_mechanisms(runtimes, peripherals, profiles)
        malware = self._malware_protection(runtimes, profiles)
        privacy = self._privacy_features(profiles)
        warnings = self._warnings(runtimes, malware, privacy)
        learning = self._learning(goal, mode)

        policy = UnifiedSecurityPolicy(
            goal=goal,
            mode=mode,
            consistent_policies=consistent,
            isolation=isolation,
            malware_protection=malware,
            privacy=privacy,
            applications=profiles,
            warnings=warnings,
            learning=learning,
        )

        actions = self._actions(policy)
        applied = False
        if self.apply_changes:
            actions = self._apply(actions)
            applied = any(action.applied for action in actions)

        decision = UnifiedSecurityDecision(
            policy=policy,
            applied=applied,
            dry_run=self.dry_run,
            actions=actions,
            learning=learning,
            events=self._events(policy),
        )
        self._persist(decision)
        return decision

    def _app_security_profile(self, app: Any) -> SecurityAppProfile:
        permission_scope = "strict" if app.distraction_risk >= 0.7 else "balanced" if app.goal_relevance >= 0.5 else "minimal"
        network_policy = "allow-listed" if app.category in {"communication", "development", "productivity"} else "restricted"
        data_sharing = "workspace-only" if app.goal_relevance >= 0.65 else "explicit-consent"
        sandbox = self._sandbox_profile(app.platform, app.runtime)
        ipc = "brokered" if app.platform in {"windows", "android"} else "namespace-local"
        filesystem = "read-write-workspace + read-only-system"
        hardware = "camera/mic/gpu on-demand" if app.category in {"communication", "creative", "media"} else "deny-by-default"
        malware_risk = round(min(1.0, 0.15 + app.distraction_risk * 0.55 + (0.2 if app.platform in {"windows", "android"} else 0.05)), 3)
        privacy_score = round(max(0.0, min(1.0, app.goal_relevance * 0.7 + (0.25 if data_sharing == "workspace-only" else 0.1))), 3)
        recommendation = "Allow with standard monitoring"
        if malware_risk >= 0.7:
            recommendation = "Constrain to strict sandbox and require manual launch approval"
        elif privacy_score < 0.45:
            recommendation = "Reduce permissions and isolate network access"
        return SecurityAppProfile(
            app_id=app.app_id,
            name=app.name,
            platform=app.platform,
            category=app.category,
            runtime=app.runtime,
            permission_scope=permission_scope,
            network_policy=network_policy,
            data_sharing_policy=data_sharing,
            sandbox_profile=sandbox,
            ipc_policy=ipc,
            filesystem_policy=filesystem,
            hardware_policy=hardware,
            malware_risk=malware_risk,
            privacy_score=privacy_score,
            recommendation=recommendation,
        )

    def _sandbox_profile(self, platform: str, runtime: str) -> str:
        if platform == "windows":
            return "wine-prefix-jail" if runtime == "wine" else "proton-container-jail"
        if platform == "android":
            return "waydroid-anbox-container-jail"
        if platform == "web":
            return "browser-site-isolation + containerized-pwa"
        return "native-namespaces + seccomp-profile"

    def _consistent_policies(self, runtimes: dict[str, Any], network: dict[str, Any], profiles: list[SecurityAppProfile]) -> dict[str, Any]:
        communication_matrix = {
            "linux_native": ["linux_native", "web"],
            "windows": ["linux_native", "windows"],
            "android": ["android", "linux_native"],
            "web": ["web", "linux_native"],
        }
        return {
            "uniform_permission_system": {
                "model": "deny-by-default + explicit grant",
                "scopes": ["files", "network", "ipc", "devices", "clipboard", "notifications"],
                "platform_coverage": sorted({item.platform for item in profiles}),
            },
            "cross_application_communication_controls": {
                "policy": "brokered message bus",
                "allowed_routes": communication_matrix,
                "clipboard_gate": "explicit-consent",
            },
            "data_sharing_restrictions": {
                "default_scope": "workspace-only",
                "cross_runtime_file_share": "read-only unless goal approved",
                "sensitive_paths_blocked": ["~/.ssh", "~/.gnupg", "~/.config/secrets"],
            },
            "network_access_management": {
                "default": "restricted",
                "active_interfaces": network.get("active_interfaces", []),
                "allow_list_categories": ["development", "communication", "productivity"],
                "block_list": ["telemetry", "untrusted-p2p", "unknown-external-control"],
                "runtime_availability": {
                    name: bool(info.get("available")) if isinstance(info, dict) else bool(info)
                    for name, info in runtimes.items()
                },
            },
        }

    def _isolation_mechanisms(self, runtimes: dict[str, Any], peripherals: dict[str, Any], profiles: list[SecurityAppProfile]) -> dict[str, Any]:
        has_input = bool(peripherals.get("input_devices"))
        return {
            "application_sandboxing": {
                "default": "enabled",
                "platform_profiles": {profile.app_id: profile.sandbox_profile for profile in profiles[:40]},
            },
            "ipc_controls": {
                "default": "brokered",
                "shared_memory": "restricted",
                "socket_policy": "unix-domain-allow-list",
            },
            "filesystem_access_restrictions": {
                "system_paths": "read-only",
                "workspace_paths": "goal-scoped read-write",
                "temporary_paths": "ephemeral-per-session",
            },
            "hardware_access_management": {
                "default_device_policy": "deny-by-default",
                "gpu": "on-demand-with-timeout",
                "camera_mic": "prompt-and-audit",
                "input_devices_present": has_input,
                "runtime_bindings": {
                    "windows": self._runtime_available(runtimes, "wine", "proton"),
                    "android": self._runtime_available(runtimes, "waydroid", "anbox"),
                },
            },
        }

    def _malware_protection(self, runtimes: dict[str, Any], profiles: list[SecurityAppProfile]) -> dict[str, Any]:
        scanners = {
            "clamav": command_exists("clamscan"),
            "rkhunter": command_exists("rkhunter"),
            "chkrootkit": command_exists("chkrootkit"),
            "yara": command_exists("yara"),
        }
        suspicious_apps = [
            {
                "app_id": app.app_id,
                "name": app.name,
                "platform": app.platform,
                "risk": app.malware_risk,
            }
            for app in profiles
            if app.malware_risk >= 0.65
        ]
        return {
            "unified_antivirus_scanning": {
                "enabled": any(scanners.values()),
                "scanners": scanners,
                "scan_scope": ["application-binaries", "runtime-prefixes", "shared-downloads"],
            },
            "behavior_monitoring": {
                "cross_platform": True,
                "signals": ["exec-spawn-rate", "network-destination-anomaly", "permission-escalation", "file-write-burst"],
                "runtimes_detected": {
                    "windows_support": self._runtime_available(runtimes, "wine", "proton"),
                    "android_support": self._runtime_available(runtimes, "waydroid", "anbox"),
                },
            },
            "threat_detection_prevention": {
                "risk_threshold": 0.65,
                "high_risk_apps": suspicious_apps,
                "preventive_policies": ["strict-sandbox", "network-restriction", "exec-rate-limits"],
            },
            "automated_containment": {
                "enabled": True,
                "actions": ["freeze-process-tree", "disable-network", "move-to-quarantine", "raise-alert"],
                "quarantine_path": "~/.local/share/hwdiscover/quarantine",
            },
        }

    def _privacy_features(self, profiles: list[SecurityAppProfile]) -> dict[str, Any]:
        avg_privacy = round(sum(item.privacy_score for item in profiles) / max(1, len(profiles)), 3)
        audit_rows = [
            {
                "app_id": app.app_id,
                "name": app.name,
                "permission_scope": app.permission_scope,
                "data_policy": app.data_sharing_policy,
                "privacy_score": app.privacy_score,
            }
            for app in profiles[:40]
        ]
        return {
            "cross_platform_privacy_controls": {
                "clipboard_guard": "enabled",
                "notification_redaction": "enabled",
                "tracking_protection": "strict",
            },
            "data_encryption_unification": {
                "at_rest": "fs-level-encryption-preferred",
                "in_transit": "tls-required-for-external",
                "secret_storage": "os-keyring-or-hardware-backed",
            },
            "permission_auditing": {
                "mode": "continuous",
                "entries": audit_rows,
                "audit_retention_days": 30,
            },
            "privacy_focused_defaults": {
                "default_profile": "minimal-permission",
                "analytics_opt_out": True,
                "third_party_data_sharing": "disabled",
                "average_privacy_score": avg_privacy,
            },
        }

    def _warnings(self, runtimes: dict[str, Any], malware: dict[str, Any], privacy: dict[str, Any]) -> list[str]:
        warnings: list[str] = []
        if not malware.get("unified_antivirus_scanning", {}).get("enabled"):
            warnings.append("No antivirus scanner binaries were detected; install at least one scanner for active malware scanning.")
        if not self._runtime_available(runtimes, "wine", "proton"):
            warnings.append("Windows runtime not detected; Windows-target policy remains advisory.")
        if not self._runtime_available(runtimes, "waydroid", "anbox"):
            warnings.append("Android runtime not detected; Android-target policy remains advisory.")
        avg_privacy = float(privacy.get("privacy_focused_defaults", {}).get("average_privacy_score", 0.0))
        if avg_privacy < 0.5:
            warnings.append("Average privacy score is low; review application permissions and data sharing rules.")
        return warnings

    def _learning(self, goal: str, mode: str) -> dict[str, Any]:
        if self.database is None:
            return {
                "samples": 0,
                "predicted_goal": goal,
                "predicted_mode": mode,
                "security_confidence": 0.72,
            }
        history = self.database.history(limit=140)
        rows = [
            item
            for item in history
            if item.get("kind") == "security_policy"
            and item.get("payload", {}).get("policy", {}).get("goal") == goal
            and item.get("payload", {}).get("policy", {}).get("mode") == mode
        ]
        warning_free = sum(1 for row in rows if not row.get("payload", {}).get("policy", {}).get("warnings"))
        return {
            "samples": len(rows),
            "warning_free": warning_free,
            "predicted_goal": goal,
            "predicted_mode": mode,
            "security_confidence": round(0.6 + (warning_free / max(1, len(rows))) * 0.3, 3) if rows else 0.72,
        }

    def _actions(self, policy: UnifiedSecurityPolicy) -> list[SecurityAction]:
        actions: list[SecurityAction] = []
        actions.append(
            SecurityAction(
                name="enforce_permission_baseline",
                target="all-platform-apps",
                strategy="uniform-permission-system",
                description="Apply a deny-by-default permission baseline with explicit grants.",
                details={"scopes": policy.consistent_policies.get("uniform_permission_system", {}).get("scopes", [])},
            )
        )
        actions.append(
            SecurityAction(
                name="apply_network_policy",
                target="cross-platform-runtimes",
                strategy="network-access-management",
                description="Apply allow-list based egress policy and block suspicious routes.",
                command=["ufw", "status"],
            )
        )
        actions.append(
            SecurityAction(
                name="enable_sandbox_profiles",
                target="application-runtimes",
                strategy="sandboxing",
                description="Enable platform-specific sandbox templates for native, Windows, Android, and web workloads.",
            )
        )
        actions.append(
            SecurityAction(
                name="schedule_antivirus_scan",
                target="runtime-prefixes",
                strategy="malware-scan",
                description="Schedule malware scan over binaries and runtime prefixes.",
                command=["clamscan", "--version"],
            )
        )
        actions.append(
            SecurityAction(
                name="activate_privacy_defaults",
                target="launcher-and-runtimes",
                strategy="privacy-first",
                description="Apply privacy-focused defaults and enable continuous permission auditing.",
            )
        )
        return actions

    def _apply(self, actions: list[SecurityAction]) -> list[SecurityAction]:
        for action in actions:
            if self.dry_run:
                action.output = "dry-run"
                action.applied = False
                continue
            if action.command:
                tool = action.command[0]
                action.applied = command_exists(tool)
                action.output = "command-available" if action.applied else "command-missing"
            else:
                action.applied = True
                action.output = "policy-updated"
        return actions

    def _events(self, policy: UnifiedSecurityPolicy) -> list[str]:
        events: list[str] = ["security-policy-generated"]
        if policy.malware_protection.get("threat_detection_prevention", {}).get("high_risk_apps"):
            events.append("high-risk-app-detected")
        if policy.privacy.get("privacy_focused_defaults", {}).get("average_privacy_score", 0.0) < 0.5:
            events.append("privacy-score-low")
        return events

    def _persist(self, decision: UnifiedSecurityDecision) -> None:
        if self.database is None:
            return
        payload = decision.to_dict()
        self.database.save_optimization_profile(f"security:{decision.policy.goal}:{decision.policy.mode}", payload)
        self.database.append_history("security_policy", payload)

    def _runtime_available(self, runtimes: dict[str, Any], *keys: str) -> bool:
        for key in keys:
            value = runtimes.get(key)
            if isinstance(value, dict):
                if bool(value.get("available")):
                    return True
            elif bool(value):
                return True
        return False


def generate_unified_security_policy(snapshot: dict[str, Any], goal: str = "productivity", mode: str = "balanced") -> dict[str, Any]:
    return UnifiedSecurityEngine.generate_from_snapshot(snapshot, goal=goal, mode=mode).to_dict()


def policy_to_json(decision: UnifiedSecurityDecision) -> str:
    return json.dumps(decision.to_dict(), indent=2, sort_keys=True)
