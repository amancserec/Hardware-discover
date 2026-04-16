from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from .application_compatibility import ApplicationCompatibilityEngine
from .database import HardwareDatabase


_GOAL_CATEGORY_MAP: dict[str, tuple[str, ...]] = {
    "focus": ("productivity", "development", "education"),
    "work": ("productivity", "development", "communication"),
    "productivity": ("productivity", "development", "utility", "communication"),
    "gaming": ("gaming",),
    "creative": ("creative", "media"),
    "communication": ("communication",),
    "study": ("education", "productivity"),
    "general": ("productivity", "development", "education", "creative", "communication", "gaming", "media", "browser", "utility", "system"),
}


@dataclass(slots=True)
class LauncherApplication:
    app_id: str
    name: str
    platform: str
    category: str
    runtime: str
    launch_command: str
    search_tokens: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    goal_relevance: float = 0.5
    distraction_risk: float = 0.3
    frequency_score: float = 0.0
    dependencies: list[str] = field(default_factory=list)
    prelaunch_steps: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "app_id": self.app_id,
            "name": self.name,
            "platform": self.platform,
            "category": self.category,
            "runtime": self.runtime,
            "launch_command": self.launch_command,
            "search_tokens": self.search_tokens,
            "tags": self.tags,
            "goal_relevance": self.goal_relevance,
            "distraction_risk": self.distraction_risk,
            "frequency_score": self.frequency_score,
            "dependencies": self.dependencies,
            "prelaunch_steps": self.prelaunch_steps,
        }


@dataclass(slots=True)
class LauncherAction:
    name: str
    target: str
    strategy: str
    description: str
    command: str | None = None
    applied: bool = False
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "target": self.target,
            "strategy": self.strategy,
            "description": self.description,
            "command": self.command,
            "applied": self.applied,
            "details": self.details,
        }


@dataclass(slots=True)
class UniversalLauncherPolicy:
    goal: str
    mode: str
    generated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    policy_name: str = "universal-application-launcher"
    application_discovery: dict[str, Any] = field(default_factory=dict)
    unified_interface: dict[str, Any] = field(default_factory=dict)
    launch_optimization: dict[str, Any] = field(default_factory=dict)
    goal_integration: dict[str, Any] = field(default_factory=dict)
    applications: list[LauncherApplication] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    learning: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "goal": self.goal,
            "mode": self.mode,
            "generated_at": self.generated_at,
            "policy_name": self.policy_name,
            "application_discovery": self.application_discovery,
            "unified_interface": self.unified_interface,
            "launch_optimization": self.launch_optimization,
            "goal_integration": self.goal_integration,
            "applications": [app.to_dict() for app in self.applications],
            "warnings": self.warnings,
            "learning": self.learning,
            "text": self.to_text(),
        }

    def to_text(self) -> str:
        lines = [
            f"# Universal launcher policy: {self.policy_name}",
            f"# goal={self.goal} mode={self.mode}",
            "",
            "[Application discovery]",
        ]
        for key, value in self.application_discovery.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Unified interface]")
        for key, value in self.unified_interface.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Launch optimization]")
        for key, value in self.launch_optimization.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Goal integration]")
        for key, value in self.goal_integration.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Applications]")
        for app in self.applications:
            lines.append(
                f"- {app.name}: platform={app.platform} category={app.category} runtime={app.runtime} relevance={app.goal_relevance} frequency={app.frequency_score}"
            )
        if self.warnings:
            lines.append("")
            lines.append("[Warnings]")
            lines.extend(f"- {item}" for item in self.warnings)
        return "\n".join(lines).rstrip() + "\n"


@dataclass(slots=True)
class UniversalLauncherDecision:
    policy: UniversalLauncherPolicy
    applied: bool
    dry_run: bool
    actions: list[LauncherAction] = field(default_factory=list)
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


class UniversalLauncherEngine:
    def __init__(self, database: HardwareDatabase | None, apply_changes: bool = False, dry_run: bool = True) -> None:
        self.database = database
        self.apply_changes = apply_changes
        self.dry_run = dry_run

    @classmethod
    def generate_from_snapshot(
        cls,
        snapshot: dict[str, Any],
        goal: str = "productivity",
        mode: str = "balanced",
        query: str = "",
        category: str = "",
        platform: str = "",
        limit: int = 30,
    ) -> UniversalLauncherDecision:
        return cls(database=None, apply_changes=False, dry_run=True).decide(
            snapshot,
            goal=goal,
            mode=mode,
            query=query,
            category=category,
            platform=platform,
            limit=limit,
        )

    def decide(
        self,
        snapshot: dict[str, Any],
        goal: str = "productivity",
        mode: str = "balanced",
        query: str = "",
        category: str = "",
        platform: str = "",
        limit: int = 30,
    ) -> UniversalLauncherDecision:
        inventory = snapshot.get("inventory", {})
        applications = inventory.get("applications", {})
        runtimes = applications.get("runtimes", {})
        desktop_entries = applications.get("desktop_entries", [])
        package_managers = applications.get("package_managers", {})
        container_support = applications.get("container_support", {})

        compatibility = ApplicationCompatibilityEngine(database=None, apply_changes=False, dry_run=True).decide(snapshot, goal=goal, mode=mode)
        compatibility_profiles = compatibility.policy.application_profiles

        usage = self._usage_stats()
        normalized_apps = self._build_catalog(desktop_entries, compatibility_profiles, runtimes, usage)
        discovered = self._discover_cross_platform(normalized_apps, runtimes, container_support)

        filtered = self._filter_apps(normalized_apps, goal=goal, query=query, category=category, platform=platform, limit=limit)
        unified_interface = self._interface_summary(filtered, goal=goal, query=query, category=category, platform=platform)

        cpu = inventory.get("cpu", {})
        memory = inventory.get("memory", {})
        gpu = inventory.get("gpu", {})
        health = snapshot.get("health", {})
        launch_optimization = self._launch_optimization(filtered, usage, cpu, memory, gpu, health, mode=mode)
        goal_integration = self._goal_integration(filtered, usage, goal)
        warnings = self._warnings(runtimes, filtered)
        learning = self._learning(filtered, usage, goal, mode)

        policy = UniversalLauncherPolicy(
            goal=goal,
            mode=mode,
            application_discovery={
                "linux_native_scanned": discovered.get("linux_native_count", 0),
                "windows_detected": discovered.get("windows_count", 0),
                "android_discovered": discovered.get("android_count", 0),
                "web_containerized": discovered.get("web_count", 0),
                "runtime_availability": {
                    name: bool(info.get("available")) if isinstance(info, dict) else bool(info)
                    for name, info in runtimes.items()
                },
                "package_manager_support": {name: bool(value) for name, value in package_managers.items()},
            },
            unified_interface=unified_interface,
            launch_optimization=launch_optimization,
            goal_integration=goal_integration,
            applications=filtered,
            warnings=warnings,
            learning=learning,
        )

        actions = self._build_actions(filtered, launch_optimization)
        applied = False
        if self.apply_changes:
            actions = self._apply(actions)
            applied = any(item.applied for item in actions)

        decision = UniversalLauncherDecision(
            policy=policy,
            applied=applied,
            dry_run=self.dry_run,
            actions=actions,
            learning=learning,
            events=self._events(filtered, goal_integration),
        )
        self._persist(decision)
        return decision

    def _build_catalog(
        self,
        desktop_entries: list[dict[str, Any]],
        compatibility_profiles: list[Any],
        runtimes: dict[str, Any],
        usage: dict[str, Any],
    ) -> list[LauncherApplication]:
        by_id: dict[str, LauncherApplication] = {}

        for profile in compatibility_profiles:
            app_id = str(profile.app_id)
            launch_command = self._launch_command(profile.platform, profile.runtime, profile.name, "")
            frequency = float(usage.get("by_app", {}).get(app_id, 0))
            by_id[app_id] = LauncherApplication(
                app_id=app_id,
                name=profile.name,
                platform=profile.platform,
                category=profile.category,
                runtime=profile.runtime,
                launch_command=launch_command,
                search_tokens=self._tokens(profile.name, profile.category, profile.platform, profile.runtime),
                tags=[profile.platform, profile.category, profile.runtime],
                goal_relevance=float(profile.goal_relevance),
                distraction_risk=float(profile.distraction_risk),
                frequency_score=frequency,
                dependencies=self._dependencies(profile.platform, profile.runtime),
                prelaunch_steps=self._prelaunch_steps(profile.platform, profile.runtime),
            )

        for index, entry in enumerate(desktop_entries if isinstance(desktop_entries, list) else []):
            if not isinstance(entry, dict):
                continue
            app_id = str(entry.get("id") or entry.get("name") or f"desktop-{index}")
            if app_id in by_id:
                continue
            name = str(entry.get("name") or app_id)
            exec_line = str(entry.get("exec") or "").strip()
            platform = self._platform_from_exec(exec_line)
            runtime = self._runtime_from_platform(platform, runtimes)
            category = self._category_from_entry(entry)
            by_id[app_id] = LauncherApplication(
                app_id=app_id,
                name=name,
                platform=platform,
                category=category,
                runtime=runtime,
                launch_command=self._launch_command(platform, runtime, name, exec_line),
                search_tokens=self._tokens(name, category, platform, runtime, " ".join(entry.get("keywords", []))),
                tags=[platform, category, runtime],
                goal_relevance=0.55,
                distraction_risk=0.35,
                frequency_score=float(usage.get("by_app", {}).get(app_id, 0)),
                dependencies=self._dependencies(platform, runtime),
                prelaunch_steps=self._prelaunch_steps(platform, runtime),
            )

        # Ensure every platform has at least one launch surface when the runtime exists.
        fallback_map = {
            "linux_native": ("native-shell", "Native Applications", "native-linux", "xdg-open ."),
            "windows": ("windows-shell", "Windows Applications", "wine", "wine explorer /desktop=hwdiscover,1280x720"),
            "android": ("android-shell", "Android Applications", "waydroid", "waydroid show-full-ui"),
            "web": ("web-shell", "Web Applications", "web-container", "xdg-open https://"),
        }
        present_platforms = {app.platform for app in by_id.values()}
        for platform, (app_id, name, runtime, command) in fallback_map.items():
            if platform in present_platforms:
                continue
            if platform == "windows" and not self._runtime_available(runtimes, "wine", "proton"):
                continue
            if platform == "android" and not self._runtime_available(runtimes, "waydroid", "anbox"):
                continue
            by_id[app_id] = LauncherApplication(
                app_id=app_id,
                name=name,
                platform=platform,
                category="utility",
                runtime=runtime,
                launch_command=command,
                search_tokens=self._tokens(name, "utility", platform, runtime),
                tags=[platform, "utility", runtime],
                goal_relevance=0.5,
                distraction_risk=0.2,
                frequency_score=float(usage.get("by_app", {}).get(app_id, 0)),
                dependencies=self._dependencies(platform, runtime),
                prelaunch_steps=self._prelaunch_steps(platform, runtime),
            )

        return list(by_id.values())

    def _discover_cross_platform(
        self,
        apps: list[LauncherApplication],
        runtimes: dict[str, Any],
        container_support: dict[str, Any],
    ) -> dict[str, Any]:
        by_platform = {
            "linux_native_count": sum(1 for app in apps if app.platform == "linux_native"),
            "windows_count": sum(1 for app in apps if app.platform == "windows"),
            "android_count": sum(1 for app in apps if app.platform == "android"),
            "web_count": sum(1 for app in apps if app.platform == "web"),
        }
        by_platform["windows_indexing_enabled"] = self._runtime_available(runtimes, "wine", "proton")
        by_platform["android_runtime_enabled"] = self._runtime_available(runtimes, "waydroid", "anbox")
        by_platform["web_containerization_enabled"] = bool(container_support.get("flatpak") or container_support.get("bubblewrap") or container_support.get("docker") or container_support.get("podman"))
        return by_platform

    def _filter_apps(
        self,
        apps: list[LauncherApplication],
        goal: str,
        query: str,
        category: str,
        platform: str,
        limit: int,
    ) -> list[LauncherApplication]:
        wanted_categories = set(_GOAL_CATEGORY_MAP.get(goal.lower(), _GOAL_CATEGORY_MAP["general"]))
        query_tokens = [item.strip().lower() for item in query.split() if item.strip()]
        category_filter = category.strip().lower()
        platform_filter = platform.strip().lower()

        scored: list[tuple[LauncherApplication, float]] = []
        for app in apps:
            if category_filter and app.category.lower() != category_filter:
                continue
            if platform_filter and app.platform.lower() != platform_filter:
                continue
            if app.category in wanted_categories:
                goal_bias = 1.0
            elif goal.lower() == "general":
                goal_bias = 0.85
            else:
                goal_bias = 0.5

            token_match = 1.0
            if query_tokens:
                joined = " ".join(app.search_tokens).lower()
                hits = sum(1 for token in query_tokens if token in joined)
                if hits == 0:
                    continue
                token_match = 1.0 + (hits / max(1, len(query_tokens)))

            productivity_score = app.goal_relevance * (1.0 - app.distraction_risk * 0.5)
            frequency_bonus = min(0.4, app.frequency_score / 20.0)
            score = (productivity_score + frequency_bonus) * goal_bias * token_match
            scored.append((app, score))

        scored.sort(key=lambda item: item[1], reverse=True)
        max_limit = max(1, min(200, limit))
        return [item[0] for item in scored[:max_limit]]

    def _interface_summary(
        self,
        apps: list[LauncherApplication],
        goal: str,
        query: str,
        category: str,
        platform: str,
    ) -> dict[str, Any]:
        categories = sorted({app.category for app in apps})
        platforms = sorted({app.platform for app in apps})
        return {
            "consistent_presentation": {
                "fields": ["name", "platform", "category", "runtime", "goal_relevance", "frequency_score", "launch_command"],
                "entry_count": len(apps),
            },
            "cross_platform_search": {
                "query": query,
                "searchable_fields": ["name", "category", "platform", "runtime", "tags", "keywords"],
                "result_count": len(apps),
            },
            "categorized_browsing": {
                "categories": categories,
                "platforms": platforms,
                "requested_category": category,
                "requested_platform": platform,
            },
            "goal_based_filtering": {
                "goal": goal,
                "goal_category_preference": list(_GOAL_CATEGORY_MAP.get(goal.lower(), _GOAL_CATEGORY_MAP["general"])),
                "retained_apps": len(apps),
            },
        }

    def _launch_optimization(
        self,
        apps: list[LauncherApplication],
        usage: dict[str, Any],
        cpu: dict[str, Any],
        memory: dict[str, Any],
        gpu: dict[str, Any],
        health: dict[str, Any],
        mode: str,
    ) -> dict[str, Any]:
        memory_total = float(memory.get("total_mb") or 0.0)
        memory_available = float(memory.get("available_mb") or 0.0)
        memory_pressure = round(max(0.0, min(1.0, 1.0 - (memory_available / memory_total))) if memory_total > 0 else 0.0, 3)
        core_count = int(cpu.get("logical_cores") or 1)
        thermal = health.get("max_temperature_c")

        frequent = sorted(apps, key=lambda item: (item.frequency_score, item.goal_relevance), reverse=True)[:8]
        preload = [app.app_id for app in frequent if app.frequency_score > 0 or app.goal_relevance >= 0.75]

        queue: list[dict[str, Any]] = []
        for app in apps[:20]:
            weight = app.goal_relevance * (1.0 - app.distraction_risk * 0.4)
            delay_ms = int(max(0, 800 - weight * 500))
            if memory_pressure >= 0.8 and app.category not in {"productivity", "development", "education"}:
                delay_ms += 400
            if isinstance(thermal, (int, float)) and float(thermal) >= 85 and app.platform in {"windows", "android"}:
                delay_ms += 300
            queue.append(
                {
                    "app_id": app.app_id,
                    "platform": app.platform,
                    "launch_delay_ms": delay_ms,
                    "resource_priority": "high" if app.goal_relevance >= 0.75 else "normal" if app.goal_relevance >= 0.45 else "low",
                }
            )

        dependency_preload: dict[str, list[str]] = {}
        for app in apps[:20]:
            dependency_preload[app.app_id] = app.dependencies

        return {
            "fast_startup": {
                "strategy": "pre-index-launch-commands-and-runtime-handlers",
                "mode": mode,
                "core_count": core_count,
                "gpu_available": bool(gpu.get("adapters")),
            },
            "frequent_app_preload": {
                "preload_app_ids": preload,
                "history_samples": usage.get("samples", 0),
            },
            "resource_aware_launch_scheduling": {
                "memory_pressure": memory_pressure,
                "thermal_max_c": thermal,
                "queue": queue,
            },
            "dependency_preloading": {
                "per_app": dependency_preload,
                "shared_primitives": ["icon_cache", "desktop_db", "runtime_loader_cache"],
            },
        }

    def _goal_integration(self, apps: list[LauncherApplication], usage: dict[str, Any], goal: str) -> dict[str, Any]:
        associations: dict[str, dict[str, Any]] = {}
        recommendations: list[dict[str, Any]] = []

        for app in apps:
            productivity_score = round(app.goal_relevance * (1.0 - app.distraction_risk * 0.5) + min(0.3, app.frequency_score / 25.0), 3)
            associations[app.app_id] = {
                "name": app.name,
                "goal": goal,
                "category": app.category,
                "platform": app.platform,
                "productivity_score": productivity_score,
            }
            recommendations.append(
                {
                    "app_id": app.app_id,
                    "name": app.name,
                    "platform": app.platform,
                    "reason": f"High goal relevance for {goal} with score {productivity_score}",
                    "productivity_score": productivity_score,
                }
            )

        recommendations.sort(key=lambda item: item["productivity_score"], reverse=True)
        usage_by_platform = usage.get("by_platform", {})

        return {
            "application_goal_association": associations,
            "usage_tracking": {
                "samples": usage.get("samples", 0),
                "by_platform": usage_by_platform,
                "top_used_apps": usage.get("top_apps", []),
            },
            "productivity_scoring": {
                "formula": "goal_relevance * (1 - distraction_risk * 0.5) + usage_bonus",
                "top_scores": recommendations[:10],
            },
            "recommendations": recommendations[:12],
        }

    def _warnings(self, runtimes: dict[str, Any], apps: list[LauncherApplication]) -> list[str]:
        warnings: list[str] = []
        if not apps:
            warnings.append("No applications were indexed; launcher catalog is empty.")
        if any(app.platform == "windows" for app in apps) and not self._runtime_available(runtimes, "wine", "proton"):
            warnings.append("Windows apps are indexed but neither Wine nor Proton runtime is available.")
        if any(app.platform == "android" for app in apps) and not self._runtime_available(runtimes, "waydroid", "anbox"):
            warnings.append("Android apps are indexed but neither Waydroid nor Anbox runtime is available.")
        return warnings

    def _learning(self, apps: list[LauncherApplication], usage: dict[str, Any], goal: str, mode: str) -> dict[str, Any]:
        if self.database is None:
            return {
                "samples": usage.get("samples", 0),
                "predicted_goal": goal,
                "predicted_mode": mode,
                "catalog_size": len(apps),
            }
        history = self.database.history(limit=160)
        launcher_history = [entry for entry in history if entry.get("kind") == "launcher_policy"]
        return {
            "samples": len(launcher_history),
            "predicted_goal": goal,
            "predicted_mode": mode,
            "catalog_size": len(apps),
            "stability_bias": round(min(0.98, 0.6 + (len(launcher_history) / 300.0)), 3),
        }

    def _build_actions(self, apps: list[LauncherApplication], optimization: dict[str, Any]) -> list[LauncherAction]:
        actions: list[LauncherAction] = []
        for app in apps[:15]:
            actions.append(
                LauncherAction(
                    name="index_app",
                    target=app.app_id,
                    strategy="unified-catalog",
                    description=f"Index {app.name} in unified launcher catalog.",
                    details={"platform": app.platform, "runtime": app.runtime},
                )
            )
        for app_id in optimization.get("frequent_app_preload", {}).get("preload_app_ids", []):
            actions.append(
                LauncherAction(
                    name="preload_app",
                    target=app_id,
                    strategy="fast-start",
                    description=f"Preload launcher metadata and runtime handler for {app_id}.",
                )
            )
        for app in apps[:8]:
            actions.append(
                LauncherAction(
                    name="prepare_dependencies",
                    target=app.app_id,
                    strategy="dependency-preload",
                    description=f"Prepare runtime dependencies for {app.name}.",
                    command="; ".join(app.prelaunch_steps) if app.prelaunch_steps else None,
                    details={"dependencies": app.dependencies},
                )
            )
        return actions

    def _apply(self, actions: list[LauncherAction]) -> list[LauncherAction]:
        for action in actions:
            if self.dry_run:
                action.applied = False
                continue
            action.applied = action.name in {"index_app", "preload_app", "prepare_dependencies"}
        return actions

    def _events(self, apps: list[LauncherApplication], goal_integration: dict[str, Any]) -> list[str]:
        events: list[str] = []
        if apps:
            events.append("launcher-catalog-built")
        if goal_integration.get("recommendations"):
            events.append("launcher-recommendations-updated")
        return events

    def _persist(self, decision: UniversalLauncherDecision) -> None:
        if self.database is None:
            return
        payload = decision.to_dict()
        self.database.save_optimization_profile(f"launcher:{decision.policy.goal}:{decision.policy.mode}", payload)
        self.database.append_history("launcher_policy", payload)

    def _usage_stats(self) -> dict[str, Any]:
        if self.database is None:
            return {"samples": 0, "by_app": {}, "by_platform": {}, "top_apps": []}
        history = self.database.history(limit=240)
        launch_entries = [entry for entry in history if entry.get("kind") == "app_launch"]
        by_app: dict[str, int] = {}
        by_platform: dict[str, int] = {}
        for entry in launch_entries:
            payload = entry.get("payload", {})
            app_id = str(payload.get("app_id") or "unknown")
            platform = str(payload.get("platform") or "unknown")
            by_app[app_id] = by_app.get(app_id, 0) + 1
            by_platform[platform] = by_platform.get(platform, 0) + 1
        top_apps = [
            {"app_id": app_id, "launch_count": count}
            for app_id, count in sorted(by_app.items(), key=lambda item: item[1], reverse=True)[:12]
        ]
        return {
            "samples": len(launch_entries),
            "by_app": by_app,
            "by_platform": by_platform,
            "top_apps": top_apps,
        }

    def _platform_from_exec(self, exec_line: str) -> str:
        lower = exec_line.lower()
        if any(token in lower for token in ("wine", "proton", ".exe")):
            return "windows"
        if any(token in lower for token in ("waydroid", "anbox", "android", ".apk")):
            return "android"
        if any(token in lower for token in ("http://", "https://", "pwa", "webapp", "browser")):
            return "web"
        return "linux_native"

    def _runtime_from_platform(self, platform: str, runtimes: dict[str, Any]) -> str:
        if platform == "windows":
            if self._runtime_available(runtimes, "proton"):
                return "proton"
            return "wine"
        if platform == "android":
            if self._runtime_available(runtimes, "waydroid"):
                return "waydroid"
            return "anbox"
        if platform == "web":
            return "web-container"
        return "native-linux"

    def _runtime_available(self, runtimes: dict[str, Any], *keys: str) -> bool:
        for key in keys:
            value = runtimes.get(key)
            if isinstance(value, dict):
                if bool(value.get("available")):
                    return True
            elif bool(value):
                return True
        return False

    def _category_from_entry(self, entry: dict[str, Any]) -> str:
        values = " ".join(str(item).lower() for item in entry.get("categories", []))
        if "game" in values:
            return "gaming"
        if any(token in values for token in ("office", "utility", "accessories")):
            return "productivity"
        if any(token in values for token in ("development", "ide", "programming")):
            return "development"
        if any(token in values for token in ("education", "science")):
            return "education"
        if any(token in values for token in ("audio", "video", "graphics")):
            return "creative"
        if any(token in values for token in ("network", "chat", "mail", "instantmessaging")):
            return "communication"
        if any(token in values for token in ("web", "browser")):
            return "browser"
        return "utility"

    def _launch_command(self, platform: str, runtime: str, name: str, exec_line: str) -> str:
        if exec_line:
            return exec_line
        if platform == "windows":
            if runtime == "proton":
                return f"proton run '{name}.exe'"
            return f"wine '{name}.exe'"
        if platform == "android":
            if runtime == "anbox":
                return f"anbox launch --package={name}"
            return f"waydroid app launch {name}"
        if platform == "web":
            return f"xdg-open https://app.{name.lower().replace(' ', '-')}.local"
        return f"gtk-launch {name}"

    def _dependencies(self, platform: str, runtime: str) -> list[str]:
        if platform == "windows":
            return [runtime, "dxvk", "vkd3d", "font-cache"]
        if platform == "android":
            return [runtime, "binder", "ashmem", "wayland-bridge"]
        if platform == "web":
            return ["web-container", "network-stack", "cache-storage"]
        return ["desktop-file", "icon-cache", "shared-libs"]

    def _prelaunch_steps(self, platform: str, runtime: str) -> list[str]:
        if platform == "windows":
            return [f"{runtime} --version", "env WINEDEBUG=-all true"]
        if platform == "android":
            if runtime == "anbox":
                return ["anbox session-manager --single-window"]
            return ["waydroid session start", "waydroid show-full-ui --help"]
        if platform == "web":
            return ["xdg-settings get default-web-browser", "true"]
        return ["update-desktop-database ~/.local/share/applications || true"]

    def _tokens(self, *values: str) -> list[str]:
        tokens: list[str] = []
        for value in values:
            for token in str(value).replace("/", " ").replace("_", " ").replace("-", " ").split():
                token = token.strip().lower()
                if token and token not in tokens:
                    tokens.append(token)
        return tokens


def generate_universal_launcher_policy(
    snapshot: dict[str, Any],
    goal: str = "productivity",
    mode: str = "balanced",
    query: str = "",
    category: str = "",
    platform: str = "",
    limit: int = 30,
) -> dict[str, Any]:
    return UniversalLauncherEngine.generate_from_snapshot(
        snapshot,
        goal=goal,
        mode=mode,
        query=query,
        category=category,
        platform=platform,
        limit=limit,
    ).to_dict()


def policy_to_json(decision: UniversalLauncherDecision) -> str:
    return json.dumps(decision.to_dict(), indent=2, sort_keys=True)
