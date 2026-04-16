from __future__ import annotations

from collections import defaultdict
from typing import Any


class WorkloadMemory:
    def __init__(self) -> None:
        self._scores: dict[str, list[float]] = defaultdict(list)
        self._notes: dict[str, list[str]] = defaultdict(list)

    def observe(self, workload: str, score: float, note: str | None = None) -> None:
        self._scores[workload].append(score)
        if note:
            self._notes[workload].append(note)

    def summary(self) -> dict[str, Any]:
        summary: dict[str, Any] = {}
        for workload, samples in self._scores.items():
            if samples:
                summary[workload] = {
                    "samples": len(samples),
                    "average_score": round(sum(samples) / len(samples), 3),
                    "best_score": round(max(samples), 3),
                    "notes": self._notes.get(workload, [])[-5:],
                }
        return summary
