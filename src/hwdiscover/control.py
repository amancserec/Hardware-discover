from __future__ import annotations

from typing import Any

from .optimizer import ControlChange, HardwareController


class ControlFacade:
    def __init__(self, dry_run: bool = True) -> None:
        self.controller = HardwareController(dry_run=dry_run)

    def apply_changes(self, changes: list[dict[str, Any]]) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for item in changes:
            change = ControlChange(
                component=item["component"],
                setting=item["setting"],
                target=item["target"],
                source=item.get("source", "api"),
                requires_privilege=item.get("requires_privilege", True),
            )
            result = self.controller.apply(change)
            results.append(result.to_dict())
        return results
