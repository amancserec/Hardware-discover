from __future__ import annotations

from dataclasses import dataclass
from typing import Any


SUPPORTED_TARGETS = ("windows", "linux", "android", "ios")


@dataclass(slots=True)
class PlatformTargetProfile:
    target: str
    supported: bool
    transport: str
    runtime_requirements: list[str]
    notes: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "target": self.target,
            "supported": self.supported,
            "transport": self.transport,
            "runtime_requirements": self.runtime_requirements,
            "notes": self.notes,
        }


def build_platform_profiles() -> dict[str, Any]:
    profiles = {
        "windows": PlatformTargetProfile(
            target="windows",
            supported=True,
            transport="native_cli_api",
            runtime_requirements=["Python 3.11+", "hwdiscover CLI/API"],
            notes="Use hwdiscover CLI directly on Windows or consume the local API.",
        ).to_dict(),
        "linux": PlatformTargetProfile(
            target="linux",
            supported=True,
            transport="native_cli_api",
            runtime_requirements=["Python 3.11+", "hwdiscover CLI/API"],
            notes="Primary runtime for collectors, policies, and daemon workflows.",
        ).to_dict(),
        "android": PlatformTargetProfile(
            target="android",
            supported=True,
            transport="mobile_app_api",
            runtime_requirements=["Android app", "network access to hwdiscover API"],
            notes="Use the mobile client against hwdiscover API for diagnostics and control views.",
        ).to_dict(),
        "ios": PlatformTargetProfile(
            target="ios",
            supported=True,
            transport="mobile_app_api",
            runtime_requirements=["iOS app", "network access to hwdiscover API"],
            notes="Use the mobile client against hwdiscover API for diagnostics and control views.",
        ).to_dict(),
    }
    return {
        "supported_targets": list(SUPPORTED_TARGETS),
        "profiles": profiles,
    }
