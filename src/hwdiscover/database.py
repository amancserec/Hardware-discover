from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from .models import HardwareSnapshot
from .utils import sha256_json


class HardwareDatabase:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fingerprint TEXT NOT NULL,
                    collected_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_snapshots_fingerprint ON snapshots(fingerprint);
                CREATE INDEX IF NOT EXISTS idx_snapshots_collected_at ON snapshots(collected_at);

                CREATE TABLE IF NOT EXISTS baselines (
                    component TEXT PRIMARY KEY,
                    updated_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS optimization_profiles (
                    name TEXT PRIMARY KEY,
                    updated_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kind TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                );
                """
            )

    def save_snapshot(self, snapshot: HardwareSnapshot | dict[str, Any]) -> None:
        payload = snapshot.to_dict() if isinstance(snapshot, HardwareSnapshot) else snapshot
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO snapshots (fingerprint, collected_at, payload_json) VALUES (?, ?, ?)",
                (payload["fingerprint"], payload["collected_at"], json.dumps(payload, sort_keys=True)),
            )
            connection.execute(
                "INSERT INTO history (kind, created_at, payload_json) VALUES (?, ?, ?)",
                ("snapshot", payload["collected_at"], json.dumps(payload, sort_keys=True)),
            )

    def save_baseline(self, component: str, payload: dict[str, Any]) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO baselines (component, updated_at, payload_json) VALUES (?, ?, ?) "
                "ON CONFLICT(component) DO UPDATE SET updated_at=excluded.updated_at, payload_json=excluded.payload_json",
                (component, now, json.dumps(payload, sort_keys=True)),
            )

    def save_optimization_profile(self, name: str, payload: dict[str, Any]) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO optimization_profiles (name, updated_at, payload_json) VALUES (?, ?, ?) "
                "ON CONFLICT(name) DO UPDATE SET updated_at=excluded.updated_at, payload_json=excluded.payload_json",
                (name, now, json.dumps(payload, sort_keys=True)),
            )

    def append_history(self, kind: str, payload: dict[str, Any]) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO history (kind, created_at, payload_json) VALUES (?, ?, ?)",
                (kind, now, json.dumps(payload, sort_keys=True)),
            )

    def latest_snapshot(self) -> dict[str, Any] | None:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT payload_json FROM snapshots ORDER BY collected_at DESC, id DESC LIMIT 1"
            ).fetchone()
        return json.loads(row[0]) if row else None

    def latest_baselines(self) -> dict[str, Any]:
        with self.connect() as connection:
            rows = connection.execute("SELECT component, payload_json FROM baselines ORDER BY component").fetchall()
        return {row[0]: json.loads(row[1]) for row in rows}

    def latest_profiles(self) -> dict[str, Any]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT name, payload_json FROM optimization_profiles ORDER BY name"
            ).fetchall()
        return {row[0]: json.loads(row[1]) for row in rows}

    def history(self, limit: int = 100) -> list[dict[str, Any]]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT kind, created_at, payload_json FROM history ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {"kind": row[0], "created_at": row[1], "payload": json.loads(row[2])}
            for row in rows
        ]


def build_fingerprint(snapshot: dict[str, Any]) -> str:
    stable = {
        "system": snapshot.get("system", {}),
        "cpu": snapshot.get("inventory", {}).get("cpu", {}),
        "gpu": snapshot.get("inventory", {}).get("gpu", {}),
        "memory": snapshot.get("inventory", {}).get("memory", {}),
        "storage": snapshot.get("inventory", {}).get("storage", {}),
        "network": snapshot.get("inventory", {}).get("network", {}),
        "timers": snapshot.get("inventory", {}).get("timers", {}),
        "firmware": snapshot.get("inventory", {}).get("firmware", {}),
        "sensors": snapshot.get("inventory", {}).get("sensors", {}),
    }
    return sha256_json(stable)
