from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(slots=True)
class HardwareSnapshot:
    fingerprint: str
    collected_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    system: dict[str, Any] = field(default_factory=dict)
    inventory: dict[str, Any] = field(default_factory=dict)
    benchmarks: dict[str, Any] = field(default_factory=dict)
    health: dict[str, Any] = field(default_factory=dict)
    baselines: dict[str, Any] = field(default_factory=dict)
    alerts: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "fingerprint": self.fingerprint,
            "collected_at": self.collected_at,
            "system": self.system,
            "inventory": self.inventory,
            "benchmarks": self.benchmarks,
            "health": self.health,
            "baselines": self.baselines,
            "alerts": self.alerts,
        }


@dataclass(slots=True)
class HardwareMetric:
    component: str
    name: str
    value: Any
    unit: str | None = None
    source: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "component": self.component,
            "name": self.name,
            "value": self.value,
            "unit": self.unit,
            "source": self.source,
        }
