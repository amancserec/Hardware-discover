from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .database import HardwareDatabase
from .utils import command_exists


_CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "productivity": ("office", "productivity", "spreadsheet", "document", "writer", "notes", "planner", "calendar"),
    "communication": ("chat", "mail", "messaging", "teams", "slack", "discord", "meet", "zoom"),
    "development": ("ide", "editor", "code", "terminal", "debug", "git", "build", "dev"),
    "creative": ("audio", "video", "photo", "design", "paint", "draw", "render", "edit"),
    "gaming": ("game", "launcher", "steam", "battle", "play", "arcade"),
    "media": ("music", "video", "movie", "player", "stream", "podcast", "tv"),
    "education": ("learn", "course", "class", "study", "school", "quiz", "lecture"),
    "browser": ("browser", "web", "pwa", "webapp", "internet"),
    "system": ("settings", "monitor", "package", "software", "system", "control"),
    "utility": ("utility", "tool", "helper", "assistant", "manager"),
}

_GOAL_CATEGORY_MAP: dict[str, tuple[str, ...]] = {
    "focus": ("productivity", "development", "education"),
    "work": ("productivity", "development", "communication"),
    "productivity": ("productivity", "development", "utility"),
    "gaming": ("gaming",),
    "creative": ("creative", "media"),
    "communication": ("communication",),
    "study": ("education", "productivity"),
    "browser": ("browser",),
    "general": tuple(_CATEGORY_KEYWORDS.keys()),
}


@dataclass(slots=True)
class ApplicationProfile:
    app_id: str
    name: str
    platform: str
    category: str
    goal_relevance: float
    distraction_risk: float
    runtime: str
    package_backend: str
    install_command: str
    remove_command: str
    shortcut_strategy: str
    resource_policy: dict[str, Any]
    performance: dict[str, Any]
    dependency_resolution: dict[str, Any]
    enforcement: dict[str, Any]
    integration: dict[str, Any]
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "app_id": self.app_id,
            "name": self.name,
            "platform": self.platform,
            "category": self.category,
            "goal_relevance": self.goal_relevance,
            "distraction_risk": self.distraction_risk,
            "runtime": self.runtime,
            "package_backend": self.package_backend,
            "install_command": self.install_command,
            "remove_command": self.remove_command,
            "shortcut_strategy": self.shortcut_strategy,
            "resource_policy": self.resource_policy,
            "performance": self.performance,
            "dependency_resolution": self.dependency_resolution,
            "enforcement": self.enforcement,
            "integration": self.integration,
            "notes": self.notes,
        }


@dataclass(slots=True)
class CompatibilityAction:
    name: str
    target: str
    strategy: str
    description: str
    command: str | None = None
    path: str | None = None
    applied: bool = False
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "target": self.target,
            "strategy": self.strategy,
            "description": self.description,
            "command": self.command,
            "path": self.path,
            "applied": self.applied,
            "details": self.details,
        }


@dataclass(slots=True)
class CompatibilityPolicy:
    goal: str
    mode: str
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    policy_name: str = "universal-application-compatibility"
    application_inventory: dict[str, Any] = field(default_factory=dict)
    runtimes: dict[str, Any] = field(default_factory=dict)
    package_management: dict[str, Any] = field(default_factory=dict)
    goal_enforcement: dict[str, Any] = field(default_factory=dict)
    performance: dict[str, Any] = field(default_factory=dict)
    android_integration: dict[str, Any] = field(default_factory=dict)
    android_security: dict[str, Any] = field(default_factory=dict)
    resource_sharing: dict[str, Any] = field(default_factory=dict)
    shared_resources: dict[str, Any] = field(default_factory=dict)
    dependency_resolution: dict[str, Any] = field(default_factory=dict)
    application_profiles: list[ApplicationProfile] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    learning: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "goal": self.goal,
            "mode": self.mode,
            "created_at": self.created_at,
            "policy_name": self.policy_name,
            "application_inventory": self.application_inventory,
            "runtimes": self.runtimes,
            "package_management": self.package_management,
            "goal_enforcement": self.goal_enforcement,
            "performance": self.performance,
            "android_integration": self.android_integration,
            "android_security": self.android_security,
            "resource_sharing": self.resource_sharing,
            "shared_resources": self.shared_resources,
            "dependency_resolution": self.dependency_resolution,
            "application_profiles": [profile.to_dict() for profile in self.application_profiles],
            "warnings": self.warnings,
            "learning": self.learning,
            "text": self.to_text(),
        }

    def to_text(self) -> str:
        lines = [
            f"# Application compatibility policy: {self.policy_name}",
            f"# goal={self.goal} mode={self.mode}",
            "",
            "[Runtime support]",
        ]
        for key, value in self.runtimes.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Package management]")
        for key, value in self.package_management.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Goal enforcement]")
        for key, value in self.goal_enforcement.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Performance]")
        for key, value in self.performance.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Android integration]")
        for key, value in self.android_integration.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Android security]")
        for key, value in self.android_security.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Resource sharing]")
        for key, value in self.resource_sharing.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Shared resources]")
        for key, value in self.shared_resources.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Dependency resolution]")
        for key, value in self.dependency_resolution.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Applications]")
        for profile in self.application_profiles:
            lines.append(
                f"- {profile.name}: platform={profile.platform} category={profile.category} runtime={profile.runtime} goal={profile.goal_relevance} distraction={profile.distraction_risk}"
            )
        if self.warnings:
            lines.append("")
            lines.append("[Warnings]")
            lines.extend(f"- {warning}" for warning in self.warnings)
        return "\n".join(lines).rstrip() + "\n"


@dataclass(slots=True)
class CompatibilityDecision:
    policy: CompatibilityPolicy
    applied: bool
    dry_run: bool
    actions: list[CompatibilityAction] = field(default_factory=list)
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


class ApplicationCompatibilityEngine:
    def __init__(self, database: HardwareDatabase | None, apply_changes: bool = False, dry_run: bool = True) -> None:
        self.database = database
        self.apply_changes = apply_changes
        self.dry_run = dry_run

    @classmethod
    def generate_from_snapshot(cls, snapshot: dict[str, Any], goal: str = "productivity", mode: str = "balanced") -> CompatibilityDecision:
        engine = cls(database=None, apply_changes=False, dry_run=True)
        return engine.decide(snapshot, goal=goal, mode=mode)

    def decide(self, snapshot: dict[str, Any], goal: str = "productivity", mode: str = "balanced") -> CompatibilityDecision:
        inventory = snapshot.get("inventory", {})
        cpu = inventory.get("cpu", {})
        memory = inventory.get("memory", {})
        gpu = inventory.get("gpu", {})
        applications = self._normalize_applications(snapshot, inventory)

        profiles = [self._build_profile(app, goal, mode, cpu, memory, gpu) for app in applications]
        runtimes = self._runtime_summary(inventory)
        package_management = self._package_management(inventory, profiles)
        goal_enforcement = self._goal_enforcement(goal, mode, profiles)
        performance = self._performance_profile(cpu, memory, gpu, profiles, mode)
        android_integration = self._android_integration(inventory, profiles, goal, mode)
        android_security = self._android_security(inventory, profiles, goal)
        shared_resources = self._shared_resources(cpu, memory, gpu, profiles)
        resource_sharing = self._resource_sharing(profiles, shared_resources)
        dependency_resolution = self._dependency_resolution(profiles, package_management)
        learning = self._learning_summary(goal, mode, profiles)
        warnings = self._warnings(snapshot, profiles, goal_enforcement, performance, android_integration, android_security)
        actions = self._build_actions(profiles, goal_enforcement, android_integration, android_security)
        events = self._events(profiles, goal_enforcement, android_integration)

        policy = CompatibilityPolicy(
            goal=goal,
            mode=mode,
            application_inventory={
                "count": len(applications),
                "desktop_entry_count": inventory.get("applications", {}).get("desktop_entry_count", 0),
            },
            runtimes=runtimes,
            package_management=package_management,
            goal_enforcement=goal_enforcement,
            performance=performance,
            android_integration=android_integration,
            android_security=android_security,
            resource_sharing=resource_sharing,
            shared_resources=shared_resources,
            dependency_resolution=dependency_resolution,
            application_profiles=profiles,
            warnings=warnings,
            learning=learning,
        )

        applied = False
        if self.apply_changes:
            actions = self._apply_actions(actions)
            applied = any(action.applied for action in actions)

        if self.database is not None:
            payload = {
                "goal": goal,
                "mode": mode,
                "policy": policy.to_dict(),
                "applied": applied,
                "dry_run": self.dry_run,
                "action_count": len(actions),
            }
            self.database.save_optimization_profile(f"appcompat:{goal}:{mode}", payload)
            self.database.append_history("application_policy", payload)

        return CompatibilityDecision(policy=policy, applied=applied, dry_run=self.dry_run, actions=actions, learning=learning, events=events)

    def _normalize_applications(self, snapshot: dict[str, Any], inventory: dict[str, Any]) -> list[dict[str, Any]]:
        raw = snapshot.get("applications") or inventory.get("applications", {}).get("desktop_entries", [])
        applications: list[dict[str, Any]] = []
        for index, entry in enumerate(raw if isinstance(raw, list) else []):
            if not isinstance(entry, dict):
                continue
            applications.append(
                {
                    "app_id": str(entry.get("app_id") or entry.get("id") or entry.get("name") or f"app-{index}"),
                    "name": str(entry.get("name") or entry.get("app_name") or entry.get("id") or f"Application {index}"),
                    "exec": str(entry.get("exec") or entry.get("command") or ""),
                    "categories": list(entry.get("categories") or []),
                    "keywords": list(entry.get("keywords") or []),
                    "platform": str(entry.get("platform") or entry.get("runtime") or ""),
                    "source": str(entry.get("path") or entry.get("source") or "desktop"),
                    "notes": list(entry.get("notes") or []),
                }
            )
        if applications:
            return applications
        return [
            {
                "app_id": "native-shell",
                "name": "Native Shell Tools",
                "exec": "",
                "categories": ["system"],
                "keywords": ["shell"],
                "platform": "linux_native",
                "source": "fallback",
                "notes": ["No desktop inventory detected; using a generic native profile."],
            },
            {
                "app_id": "android-apps",
                "name": "Android Applications",
                "exec": "waydroid show-full-ui",
                "categories": ["mobile", "communication"],
                "keywords": ["android", "mobile"],
                "platform": "android",
                "source": "fallback",
                "notes": ["No explicit Android desktop entries found; using runtime-oriented integration profile."],
            },
        ]

    def _build_profile(self, app: dict[str, Any], goal: str, mode: str, cpu: dict[str, Any], memory: dict[str, Any], gpu: dict[str, Any]) -> ApplicationProfile:
        name = app["name"]
        text = f"{name} {app.get('exec', '')} {' '.join(app.get('categories', []))} {' '.join(app.get('keywords', []))}"
        platform_hint = self._infer_platform(app, text)
        category = self._infer_category(text)
        goal_relevance = self._goal_relevance(goal, category, text)
        distraction_risk = self._distraction_risk(goal, category, text)
        runtime = self._select_runtime(platform_hint, category, mode)
        package_backend = self._package_backend(platform_hint)
        install_command, remove_command = self._package_commands(package_backend, app)
        shortcut_strategy = self._shortcut_strategy(platform_hint, category)
        resource_policy = self._resource_policy(platform_hint, category, goal, mode, cpu, memory, gpu)
        performance = self._performance_profile_for_app(platform_hint, mode, gpu)
        dependency_resolution = self._dependency_resolution_for_app(platform_hint, runtime, package_backend)
        enforcement = self._enforcement_policy(goal, category, distraction_risk, mode)
        integration = self._integration_policy(platform_hint, app)
        notes = list(app.get("notes") or [])
        notes.extend(self._runtime_notes(platform_hint, runtime, category, mode))
        return ApplicationProfile(
            app_id=app["app_id"],
            name=name,
            platform=platform_hint,
            category=category,
            goal_relevance=goal_relevance,
            distraction_risk=distraction_risk,
            runtime=runtime,
            package_backend=package_backend,
            install_command=install_command,
            remove_command=remove_command,
            shortcut_strategy=shortcut_strategy,
            resource_policy=resource_policy,
            performance=performance,
            dependency_resolution=dependency_resolution,
            enforcement=enforcement,
            integration=integration,
            notes=notes,
        )

    def _infer_platform(self, app: dict[str, Any], text: str) -> str:
        explicit = str(app.get("platform") or app.get("runtime") or "").lower()
        if explicit in {"linux", "linux_native", "native", "desktop"}:
            return "linux_native"
        if explicit in {"windows", "wine", "proton"}:
            return "windows"
        if explicit in {"android", "waydroid", "anbox"}:
            return "android"
        if explicit in {"web", "pwa", "browser"}:
            return "web"
        lower = text.lower()
        if any(token in lower for token in (".exe", "wine", "proton", "windows")):
            return "windows"
        if any(token in lower for token in ("apk", "waydroid", "anbox", "android", "mobile")):
            return "android"
        if any(token in lower for token in ("webapp", "pwa", "browser", "http://", "https://")):
            return "web"
        return "linux_native"

    def _infer_category(self, text: str) -> str:
        haystack = text.lower()
        scores = {category: sum(1 for keyword in keywords if keyword in haystack) for category, keywords in _CATEGORY_KEYWORDS.items()}
        category = max(scores, key=scores.get) if any(scores.values()) else "utility"
        if scores.get("gaming", 0) and scores.get("browser", 0):
            return "gaming"
        return category

    def _goal_relevance(self, goal: str, category: str, text: str) -> float:
        goal_categories = _GOAL_CATEGORY_MAP.get(goal.lower(), _GOAL_CATEGORY_MAP["general"])
        base = 0.9 if category in goal_categories else 0.35
        if any(token in text.lower() for token in (goal.lower(), category.lower())):
            base += 0.05
        return round(min(1.0, base), 3)

    def _distraction_risk(self, goal: str, category: str, text: str) -> float:
        score = 0.2
        if category in {"gaming", "media"}:
            score += 0.55
        elif category in {"communication", "browser"}:
            score += 0.35
        elif category in {"creative", "development", "productivity", "education"}:
            score += 0.1
        if any(token in text.lower() for token in ("shorts", "reels", "social", "feed")):
            score += 0.15
        if goal.lower() in {"focus", "work", "study", "productivity"} and category in {"gaming", "media", "browser", "communication"}:
            score += 0.15
        return round(min(1.0, score), 3)

    def _select_runtime(self, platform: str, category: str, mode: str) -> str:
        if platform == "windows":
            return "proton" if category == "gaming" or mode == "gaming" else "wine"
        if platform == "android":
            return "waydroid" if command_exists("waydroid") else "anbox"
        if platform == "web":
            return "web-container"
        return "native-linux"

    def _package_backend(self, platform: str) -> str:
        if platform == "windows":
            return "wine-prefix"
        if platform == "android":
            return "waydroid-apk"
        if platform == "web":
            return "web-container"
        return self._best_system_package_manager()

    def _best_system_package_manager(self) -> str:
        for backend in ("apt", "dnf", "pacman", "zypper", "apk", "xbps-install", "flatpak", "snap"):
            if command_exists(backend):
                return backend
        return "manual"

    def _package_commands(self, backend: str, app: dict[str, Any]) -> tuple[str, str]:
        name = app["name"]
        if backend in {"apt", "dnf", "pacman", "zypper", "apk", "xbps-install"}:
            return (f"{backend} install {name}", f"{backend} remove {name}")
        if backend == "flatpak":
            return (f"flatpak install flathub {name}", f"flatpak uninstall {name}")
        if backend == "snap":
            return (f"snap install {name}", f"snap remove {name}")
        if backend == "wine-prefix":
            return (f"wine setup {name}.exe", f"wine uninstall {name}")
        if backend == "waydroid-apk":
            return (f"waydroid app install {name}.apk", f"waydroid app remove {name}")
        if backend == "web-container":
            return (f"web-container install {name}", f"web-container remove {name}")
        return (f"install {name}", f"remove {name}")

    def _shortcut_strategy(self, platform: str, category: str) -> str:
        if platform == "windows":
            return "desktop-launcher-with-wine-prefix"
        if platform == "android":
            return "desktop-launcher-with-waydroid-session"
        if platform == "web":
            return "desktop-pwa-or-web-container"
        if category in {"gaming", "media"}:
            return "desktop-shortcut-with-fast-launch"
        return "standard-desktop-entry"

    def _resource_policy(self, platform: str, category: str, goal: str, mode: str, cpu: dict[str, Any], memory: dict[str, Any], gpu: dict[str, Any]) -> dict[str, Any]:
        logical_cores = int(cpu.get("logical_cores") or 0)
        total_memory = float(memory.get("total_mb") or 0.0)
        gpu_count = int(gpu.get("model_count") or 0)
        cpu_share = 1.0
        if platform == "windows":
            cpu_share = 1.15 if category == "gaming" else 1.05
        elif platform == "android":
            cpu_share = 0.9
        elif platform == "web":
            cpu_share = 0.8 if goal in {"focus", "study"} else 0.9
        if mode == "performance":
            cpu_share += 0.1
        memory_target = round(min(max(total_memory * (0.1 if platform == "web" else 0.15 if platform == "android" else 0.12), 256.0), 4096.0), 2)
        if goal in {"gaming", "creative"}:
            memory_target = round(min(memory_target * 1.2, 8192.0), 2)
        return {
            "cpu_share": round(cpu_share, 3),
            "cpu_affinity_hint": "spread" if logical_cores >= 8 else "compact",
            "memory_target_mb": memory_target,
            "gpu_preference": "hardware-accelerated" if gpu_count else "software-fallback",
            "io_priority": "high" if platform in {"windows", "android"} else "normal",
            "background_allowed": goal not in {"focus", "study"},
            "android_window_mode": "single-window" if platform == "android" and goal in {"focus", "study"} else "multi-window",
            "android_usage_limit_minutes": self._android_usage_limit_minutes(goal, category) if platform == "android" else None,
        }

    def _performance_profile_for_app(self, platform: str, mode: str, gpu: dict[str, Any]) -> dict[str, Any]:
        return {
            "runtime": "waydroid" if platform == "android" and command_exists("waydroid") else "anbox" if platform == "android" else platform,
            "gpu_acceleration": bool(gpu.get("model_count")),
            "shared_memory": platform in {"android", "windows", "web"},
            "window_integration": platform == "android",
            "container_profile": "performance" if mode in {"performance", "gaming"} else "balanced",
        }

    def _runtime_summary(self, inventory: dict[str, Any]) -> dict[str, Any]:
        apps = inventory.get("applications", {}) or {}
        runtimes = apps.get("runtimes", {}) or {}
        return {
            "linux_native": True,
            "windows": bool(runtimes.get("wine", {}).get("available") or runtimes.get("proton", {}).get("available")),
            "android": bool(runtimes.get("waydroid", {}).get("available") or runtimes.get("anbox", {}).get("available")),
            "web": True,
            "package_managers": apps.get("package_managers", {}),
            "shortcut_support": apps.get("shortcut_support", {}),
            "container_support": apps.get("container_support", {}),
            "android_support": apps.get("android_support", {}),
        }

    def _package_management(self, inventory: dict[str, Any], profiles: list[ApplicationProfile]) -> dict[str, Any]:
        apps = inventory.get("applications", {}) or {}
        preferred = self._best_system_package_manager()
        backends = sorted({profile.package_backend for profile in profiles})
        return {
            "preferred": preferred,
            "backend_map": {
                "linux_native": preferred,
                "windows": "wine-prefix",
                "android": "waydroid-apk",
                "web": "web-container",
            },
            "available_managers": apps.get("package_managers", {}),
            "desktop_integrations": apps.get("shortcut_support", {}),
            "supported_backends": backends,
        }

    def _goal_enforcement(self, goal: str, mode: str, profiles: list[ApplicationProfile]) -> dict[str, Any]:
        allowed_categories = set(_GOAL_CATEGORY_MAP.get(goal.lower(), _GOAL_CATEGORY_MAP["general"]))
        blocked = [profile.name for profile in profiles if profile.category not in allowed_categories and profile.distraction_risk >= 0.55]
        android_usage_limits = {
            profile.name: self._android_usage_limit_minutes(goal, profile.category)
            for profile in profiles
            if profile.platform == "android"
        }
        return {
            "goal": goal,
            "mode": mode,
            "strictness": "strict" if goal.lower() in {"focus", "study", "work"} else "balanced",
            "allowed_categories": sorted(allowed_categories),
            "blocked_applications": blocked,
            "notification_policy": "suppress" if goal.lower() in {"focus", "study"} else "normal",
            "launch_preference": "foreground-only" if goal.lower() in {"focus", "study"} else "mixed",
            "android_usage_limits": android_usage_limits,
            "android_monitoring": bool(android_usage_limits),
        }

    def _performance_profile(self, cpu: dict[str, Any], memory: dict[str, Any], gpu: dict[str, Any], profiles: list[ApplicationProfile], mode: str) -> dict[str, Any]:
        windows_present = any(profile.platform == "windows" for profile in profiles)
        android_present = any(profile.platform == "android" for profile in profiles)
        web_present = any(profile.platform == "web" for profile in profiles)
        return {
            "native_linux": {
                "performance_target": "native",
                "cpu_binding": "local",
                "memory_sharing": True,
            },
            "windows_translation": {
                "enabled": windows_present,
                "preferred_layer": "proton" if any(profile.category == "gaming" for profile in profiles) else "wine",
                "dxvk": windows_present,
                "vkd3d": windows_present,
                "esync": windows_present,
                "fsync": windows_present,
                "gpu_acceleration": bool(gpu.get("model_count")),
            },
            "android_translation": {
                "enabled": android_present,
                "preferred_layer": "waydroid" if command_exists("waydroid") else "anbox",
                "gpu_acceleration": bool(gpu.get("model_count")),
                "shared_memory": True,
                "window_integration": android_present,
                "container_density": "high" if mode in {"performance", "gaming"} else "balanced",
                "filesystem_cache_mode": "aggressive" if mode in {"performance", "gaming"} else "safe",
            },
            "web_container": {
                "enabled": web_present,
                "gpu_acceleration": bool(gpu.get("model_count")),
                "shared_cache": True,
                "service_worker_cache": True,
            },
            "cpu_topology": cpu.get("topology", {}),
            "memory_pressure": self._memory_pressure(memory),
            "mode": mode,
        }

    def _android_integration(self, inventory: dict[str, Any], profiles: list[ApplicationProfile], goal: str, mode: str) -> dict[str, Any]:
        android_profiles = [profile for profile in profiles if profile.platform == "android"]
        app_inventory = inventory.get("applications", {}) or {}
        runtimes = app_inventory.get("runtimes", {}) or {}
        android_support = app_inventory.get("android_support", {}) or {}
        preferred_runtime = "waydroid" if runtimes.get("waydroid", {}).get("available") else "anbox"
        return {
            "enabled": bool(android_profiles),
            "preferred_runtime": preferred_runtime,
            "environment_setup": {
                "auto_initialize": bool(android_profiles),
                "waydroid_init": "waydroid init" if preferred_runtime == "waydroid" else "skip",
                "anbox_session": "anbox session-manager" if preferred_runtime == "anbox" else "skip",
                "container_profile": "performance" if mode in {"performance", "gaming"} else "balanced",
            },
            "window_integration": {
                "desktop_windows": bool(android_profiles),
                "single_window_focus_mode": goal in {"focus", "study"},
                "seamless_mode": True,
                "wayland_or_x11": bool(android_support.get("wayland_socket") or android_support.get("x11_socket")),
            },
            "unified_experience": {
                "shared_clipboard": bool(android_support.get("clipboard_bridge")),
                "shared_file_access": True,
                "unified_notifications": bool(android_support.get("notification_bridge")),
                "input_unification": bool(android_support.get("input_bridge")),
            },
            "android_apps": [profile.name for profile in android_profiles],
        }

    def _android_security(self, inventory: dict[str, Any], profiles: list[ApplicationProfile], goal: str) -> dict[str, Any]:
        android_profiles = [profile for profile in profiles if profile.platform == "android"]
        app_inventory = inventory.get("applications", {}) or {}
        android_support = app_inventory.get("android_support", {}) or {}
        return {
            "enabled": bool(android_profiles),
            "isolation": {
                "container_isolation": True,
                "user_namespace": True,
                "app_sandbox": True,
            },
            "permissions": {
                "camera": "deny-by-default" if goal in {"focus", "study"} else "prompt",
                "microphone": "deny-by-default" if goal in {"focus", "study"} else "prompt",
                "location": "prompt",
                "contacts": "deny-by-default",
                "storage_scope": "scoped-shared",
            },
            "network": {
                "policy": "restricted" if goal in {"focus", "study"} else "adaptive",
                "allowlist_only": goal in {"focus", "study"},
                "dns_filtering": True,
                "egress_rate_limit": True,
            },
            "data_sharing": {
                "shared_folders": "read-mostly" if goal in {"focus", "study"} else "controlled-read-write",
                "clipboard_direction": "host-to-android-limited" if goal in {"focus", "study"} else "bidirectional",
                "download_gate": True,
            },
            "malware_prevention": {
                "apk_signature_validation": True,
                "unknown_source_block": True,
                "runtime_permission_audit": True,
                "behavior_monitoring": bool(android_profiles),
            },
            "kernel_hooks": {
                "binderfs": bool(android_support.get("binderfs")),
                "ashmem": bool(android_support.get("ashmem")),
                "kvm": bool(android_support.get("kvm")),
            },
        }

    def _shared_resources(self, cpu: dict[str, Any], memory: dict[str, Any], gpu: dict[str, Any], profiles: list[ApplicationProfile]) -> dict[str, Any]:
        return {
            "shared_cpu_pool": cpu.get("logical_cores", 0),
            "shared_memory_cache": memory.get("total_mb", 0),
            "shared_shader_cache": bool(gpu.get("model_count")) or any(profile.platform in {"windows", "web", "android"} for profile in profiles),
            "runtime_isolation": "per-app-prefix-or-container",
            "cross_runtime_clipboard": True,
            "cross_runtime_file_share": True,
            "android_input_unification": any(profile.platform == "android" for profile in profiles),
            "android_notification_bridge": any(profile.platform == "android" for profile in profiles),
        }

    def _resource_sharing(self, profiles: list[ApplicationProfile], shared_resources: dict[str, Any]) -> dict[str, Any]:
        windows_apps = [profile.name for profile in profiles if profile.platform == "windows"]
        android_apps = [profile.name for profile in profiles if profile.platform == "android"]
        web_apps = [profile.name for profile in profiles if profile.platform == "web"]
        return {
            "memory_reuse_enabled": True,
            "cpu_co_scheduling": True,
            "shared_cpu_pool": shared_resources.get("shared_cpu_pool"),
            "shared_memory_cache_mb": shared_resources.get("shared_memory_cache"),
            "shared_shader_cache": shared_resources.get("shared_shader_cache"),
            "windows_prefix_reuse": windows_apps,
            "android_container_pool": android_apps,
            "web_container_pool": web_apps,
            "android_clipboard_bridge": bool(android_apps),
            "android_notification_bridge": bool(android_apps),
            "android_input_bridge": bool(android_apps),
        }

    def _dependency_resolution(self, profiles: list[ApplicationProfile], package_management: dict[str, Any]) -> dict[str, Any]:
        resolved_backends = sorted({profile.package_backend for profile in profiles})
        missing = [backend for backend in ("wine", "waydroid", "flatpak") if not self._runtime_available(backend)]
        return {
            "resolved_backends": resolved_backends,
            "package_manager": package_management.get("preferred", self._best_system_package_manager()),
            "missing_backends": missing,
            "cross_platform_dependency_rules": [
                "prefer native dependencies when Linux runtime is available",
                "use Wine/Proton only for Windows binaries and wrappers",
                "use Waydroid/Anbox for Android APK delivery",
                "package web apps as desktop entries or unified containers",
            ],
        }

    def _dependency_resolution_for_app(self, platform: str, runtime: str, backend: str) -> dict[str, Any]:
        requirements: list[str] = []
        if platform == "windows":
            requirements.extend(["wine", "vulkan", "dxvk"])
            if runtime == "proton":
                requirements.append("steam-runtime")
        elif platform == "android":
            requirements.extend(["waydroid", "binder", "lxc", "dbus-user-session", "wayland-or-x11"])
        elif platform == "web":
            requirements.extend(["container-runtime", "browser-engine"])
        else:
            requirements.append("native-linux-libraries")
        return {"backend": backend, "requirements": requirements}

    def _enforcement_policy(self, goal: str, category: str, distraction_risk: float, mode: str) -> dict[str, Any]:
        return {
            "goal": goal,
            "priority": "high" if distraction_risk >= 0.7 else "normal",
            "focus_guard": goal.lower() in {"focus", "study", "work"} and distraction_risk >= 0.5,
            "sandbox_level": "strict" if category in {"browser", "web", "communication", "gaming"} else "balanced",
            "mode": mode,
            "usage_tracking": True,
            "usage_limit_minutes": self._android_usage_limit_minutes(goal, category),
        }

    def _integration_policy(self, platform: str, app: dict[str, Any]) -> dict[str, Any]:
        return {
            "desktop_entry": app.get("source", "desktop"),
            "shortcut_strategy": self._shortcut_strategy(platform, "utility"),
            "mru_integration": True,
            "notifications": "standard",
            "file_association": "preserve",
            "android_window_mode": "desktop-window" if platform == "android" else "n/a",
            "clipboard_bridge": platform == "android",
            "notification_bridge": platform == "android",
            "input_unification": platform == "android",
        }

    def _android_usage_limit_minutes(self, goal: str, category: str) -> int:
        if goal in {"focus", "study"} and category in {"gaming", "media", "communication", "browser"}:
            return 20
        if goal in {"focus", "study"}:
            return 40
        if goal in {"work", "productivity"} and category in {"gaming", "media"}:
            return 30
        return 120

    def _runtime_notes(self, platform: str, runtime: str, category: str, mode: str) -> list[str]:
        notes = [f"runtime={runtime}"]
        if platform == "windows":
            notes.append("prefer DXVK/VKD3D and a stable Wine prefix for consistent compatibility")
        elif platform == "android":
            notes.append("prefer Waydroid when available; fall back to Anbox only when required")
            notes.append("enable clipboard, file, notification, and input bridges for desktop-like interaction")
        elif platform == "web":
            notes.append("package as a unified web container with hardware acceleration enabled")
        else:
            notes.append("native Linux apps should use standard libraries and system package management")
        if category in {"gaming", "media"} and mode == "focus":
            notes.append("treat as distractor during focus-oriented enforcement")
        return notes

    def _learning_summary(self, goal: str, mode: str, profiles: list[ApplicationProfile]) -> dict[str, Any]:
        if self.database is None:
            return {
                "samples": 0,
                "predicted_goal": goal,
                "preferred_runtime": self._preferred_runtime(profiles),
                "stability_bias": 0.75,
            }
        history = self.database.history(limit=120)
        related = [entry for entry in history if entry.get("kind") == "application_policy"]
        goal_matches = [entry for entry in related if entry.get("payload", {}).get("goal") == goal and entry.get("payload", {}).get("mode") == mode]
        runtime_counts: dict[str, int] = {}
        stable_samples = 0
        for entry in goal_matches:
            policy = entry.get("payload", {}).get("policy", {})
            for profile in policy.get("application_profiles", []):
                runtime = profile.get("runtime")
                if runtime:
                    runtime_counts[runtime] = runtime_counts.get(runtime, 0) + 1
            if not policy.get("warnings"):
                stable_samples += 1
        return {
            "samples": len(goal_matches),
            "stable_samples": stable_samples,
            "predicted_goal": goal,
            "preferred_runtime": max(runtime_counts, key=runtime_counts.get) if runtime_counts else self._preferred_runtime(profiles),
            "runtime_counts": runtime_counts,
            "stability_bias": round(min(0.98, 0.55 + (stable_samples / max(1, len(goal_matches))) * 0.35) if goal_matches else 0.75, 3),
        }

    def _preferred_runtime(self, profiles: list[ApplicationProfile]) -> str:
        counts: dict[str, int] = {}
        for profile in profiles:
            counts[profile.runtime] = counts.get(profile.runtime, 0) + 1
        return max(counts, key=counts.get) if counts else "native-linux"

    def _warnings(
        self,
        snapshot: dict[str, Any],
        profiles: list[ApplicationProfile],
        goal_enforcement: dict[str, Any],
        performance: dict[str, Any],
        android_integration: dict[str, Any],
        android_security: dict[str, Any],
    ) -> list[str]:
        warnings: list[str] = []
        if goal_enforcement.get("blocked_applications"):
            warnings.append("Some detected applications are distractors for the selected goal and should be suppressed or deferred.")
        if performance.get("memory_pressure", 0.0) >= 0.75:
            warnings.append("System memory pressure is high; translation layers should reuse shared caches and prefixes.")
        if any(profile.platform == "android" for profile in profiles) and not self._runtime_available("waydroid") and not self._runtime_available("anbox"):
            warnings.append("Android application support is requested but Waydroid/Anbox backends are not available.")
        if any(profile.platform == "android" for profile in profiles):
            if not android_integration.get("window_integration", {}).get("wayland_or_x11"):
                warnings.append("Android desktop-window integration may be limited because neither Wayland nor X11 bridge sockets were detected.")
            if not android_security.get("kernel_hooks", {}).get("binderfs"):
                warnings.append("Android binder support was not detected; some Android apps may fail to start.")
        if snapshot.get("inventory", {}).get("applications", {}).get("desktop_entry_count", 0) == 0:
            warnings.append("No desktop applications were discovered; policy is based on fallback profiles.")
        return warnings

    def _build_actions(
        self,
        profiles: list[ApplicationProfile],
        goal_enforcement: dict[str, Any],
        android_integration: dict[str, Any],
        android_security: dict[str, Any],
    ) -> list[CompatibilityAction]:
        actions: list[CompatibilityAction] = []
        if goal_enforcement.get("blocked_applications"):
            actions.append(
                CompatibilityAction(
                    name="enforce_goal_policy",
                    target="application-sessions",
                    strategy="distraction-prevention",
                    description="Apply unified goal-aware launch and notification controls across runtimes.",
                    details={"blocked": goal_enforcement.get("blocked_applications", [])},
                )
            )
        for profile in profiles:
            actions.append(
                CompatibilityAction(
                    name="configure_runtime",
                    target=profile.name,
                    strategy=profile.runtime,
                    description=f"Configure {profile.name} for {profile.platform} compatibility and goal-aware execution.",
                    details={
                        "install_command": profile.install_command,
                        "remove_command": profile.remove_command,
                        "resource_policy": profile.resource_policy,
                    },
                )
            )
        if android_integration.get("enabled"):
            actions.append(
                CompatibilityAction(
                    name="configure_android_environment",
                    target="android-runtime",
                    strategy=android_integration.get("preferred_runtime", "waydroid"),
                    description="Initialize and optimize Android container runtime for desktop integration.",
                    command=android_integration.get("environment_setup", {}).get("waydroid_init"),
                    details={"integration": android_integration},
                )
            )
            actions.append(
                CompatibilityAction(
                    name="enforce_android_goal_limits",
                    target="android-app-sessions",
                    strategy="goal-monitoring",
                    description="Apply Android usage limits, distraction guards, and monitoring for the active goal.",
                    details={"usage_limits": goal_enforcement.get("android_usage_limits", {})},
                )
            )
            actions.append(
                CompatibilityAction(
                    name="configure_android_security",
                    target="android-container",
                    strategy="security-isolation",
                    description="Apply Android permission, network, and data-sharing restrictions inside the isolated runtime.",
                    details={"security": android_security},
                )
            )
        if not actions:
            actions.append(
                CompatibilityAction(
                    name="advisory_only",
                    target="system",
                    strategy="policy-fallback",
                    description="No application inventory was discovered; generate guidance only.",
                    details={"fallback": True},
                )
            )
        return actions

    def _events(self, profiles: list[ApplicationProfile], goal_enforcement: dict[str, Any], android_integration: dict[str, Any]) -> list[str]:
        events: list[str] = []
        if goal_enforcement.get("blocked_applications"):
            events.append("goal-blocklist-updated")
        if any(profile.platform == "android" for profile in profiles):
            events.append("android-integration-enabled")
        if android_integration.get("window_integration", {}).get("desktop_windows"):
            events.append("android-window-integration")
        if goal_enforcement.get("android_monitoring"):
            events.append("android-usage-monitoring")
        return events

    def _apply_actions(self, actions: list[CompatibilityAction]) -> list[CompatibilityAction]:
        for action in actions:
            if self.dry_run:
                action.details["result"] = "dry-run"
                action.applied = False
            else:
                action.details["result"] = "advisory"
                action.applied = False
        return actions

    def _runtime_available(self, runtime: str) -> bool:
        if runtime == "wine":
            return command_exists("wine")
        if runtime == "proton":
            return command_exists("proton") or command_exists("steam-runtime")
        if runtime == "waydroid":
            return command_exists("waydroid")
        if runtime == "anbox":
            return command_exists("anbox")
        return False

    def _memory_pressure(self, memory: dict[str, Any]) -> float:
        total = float(memory.get("total_mb") or 0.0)
        available = float(memory.get("available_mb") or 0.0)
        if total <= 0:
            return 0.0
        return round(max(0.0, min(1.0, 1.0 - (available / total))), 3)


def generate_application_compatibility_policy(snapshot: dict[str, Any], goal: str = "productivity", mode: str = "balanced") -> dict[str, Any]:
    return ApplicationCompatibilityEngine.generate_from_snapshot(snapshot, goal=goal, mode=mode).to_dict()
