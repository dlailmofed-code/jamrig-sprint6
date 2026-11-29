from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_key TEXT UNIQUE NOT NULL,
    source_path TEXT NOT NULL,
    status TEXT NOT NULL,
    report_path TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    metadata_json TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS preferences (
    key TEXT PRIMARY KEY,
    value_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS production_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_key TEXT NOT NULL,
    stage TEXT NOT NULL,
    status TEXT NOT NULL,
    message TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


class ProjectMemory:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.executescript(SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def upsert_project(self, project_key: str, source_path: str, status: str, report_path: str | None = None, metadata: dict[str, Any] | None = None) -> None:
        payload = json.dumps(metadata or {}, ensure_ascii=False)
        with self._connect() as connection:
            connection.execute(
                """INSERT INTO projects(project_key,source_path,status,report_path,metadata_json)
                   VALUES(?,?,?,?,?) ON CONFLICT(project_key) DO UPDATE SET
                   source_path=excluded.source_path,status=excluded.status,report_path=excluded.report_path,
                   metadata_json=excluded.metadata_json,updated_at=CURRENT_TIMESTAMP""",
                (project_key, source_path, status, report_path, payload),
            )

    def record_event(self, project_key: str, stage: str, status: str, message: str = "") -> None:
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO production_events(project_key,stage,status,message) VALUES(?,?,?,?)",
                (project_key, stage, status, message),
            )

    def set_preference(self, key: str, value: Any) -> None:
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO preferences(key,value_json) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json",
                (key, json.dumps(value, ensure_ascii=False)),
            )
