"""Isolated SQLite storage for ROW AI Production Orchestrator."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import DB_PATH, ensure_dirs


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def stable_hash(obj: Any) -> str:
    encoded = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class OrchestratorStore:
    def __init__(self, db_path: Path | None = None) -> None:
        ensure_dirs()
        self.db_path = db_path or DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=30.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _init_db(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    project_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    brief TEXT NOT NULL,
                    stage_mode TEXT NOT NULL DEFAULT 'preview',
                    status TEXT NOT NULL DEFAULT 'created',
                    settings_json TEXT NOT NULL DEFAULT '{}',
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    human_approval_status TEXT NOT NULL DEFAULT 'PENDING_OWNER_REVIEW',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    shot_id TEXT NOT NULL,
                    agent_id TEXT NOT NULL,
                    dependencies_json TEXT NOT NULL DEFAULT '[]',
                    input_versions_json TEXT NOT NULL DEFAULT '{}',
                    settings_json TEXT NOT NULL DEFAULT '{}',
                    input_signature TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'queued',
                    attempt INTEGER NOT NULL DEFAULT 0,
                    max_retries INTEGER NOT NULL DEFAULT 2,
                    timestamps_json TEXT NOT NULL DEFAULT '{}',
                    outputs_json TEXT NOT NULL DEFAULT '{}',
                    checksums_json TEXT NOT NULL DEFAULT '{}',
                    evidence_json TEXT NOT NULL DEFAULT '[]',
                    error_json TEXT,
                    checkpoint_json TEXT NOT NULL DEFAULT '{}',
                    progress_pct REAL NOT NULL DEFAULT 0.0,
                    model_used TEXT,
                    tool_used TEXT,
                    duration_sec REAL NOT NULL DEFAULT 0.0,
                    FOREIGN KEY(project_id) REFERENCES projects(project_id)
                );

                CREATE TABLE IF NOT EXISTS asset_versions (
                    asset_version_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    asset_key TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    path TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    created_by_agent TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS shared_memory (
                    project_id TEXT NOT NULL,
                    mem_key TEXT NOT NULL,
                    value_json TEXT NOT NULL,
                    updated_by TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (project_id, mem_key)
                );

                CREATE TABLE IF NOT EXISTS agent_contexts (
                    project_id TEXT NOT NULL,
                    agent_id TEXT NOT NULL,
                    context_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (project_id, agent_id)
                );

                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    project_id TEXT,
                    task_id TEXT,
                    agent_id TEXT,
                    payload_json TEXT NOT NULL,
                    timestamp TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS quality_reports (
                    report_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    shot_id TEXT NOT NULL,
                    automated_status TEXT NOT NULL,
                    human_approval_status TEXT NOT NULL DEFAULT 'PENDING_OWNER_REVIEW',
                    report_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS repair_tickets (
                    ticket_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    shot_id TEXT NOT NULL,
                    task_id TEXT,
                    defect_type TEXT NOT NULL,
                    frame_numbers_json TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'open',
                    resolution_json TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS evolution_records (
                    record_id TEXT PRIMARY KEY,
                    record_type TEXT NOT NULL,
                    category TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    data_json TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'recorded',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS acceptance_ledger (
                    item_id TEXT PRIMARY KEY,
                    category TEXT NOT NULL,
                    title TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'NOT_TESTED',
                    detail TEXT NOT NULL DEFAULT '',
                    evidence_json TEXT NOT NULL DEFAULT '[]',
                    updated_at TEXT NOT NULL
                );
                """
            )

    def recover_interrupted_tasks(self) -> list[str]:
        """Mark tasks left in 'running' state after a crash/restart as 'queued' with recovery checkpoint."""
        recovered: list[str] = []
        now = utc_now()
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT task_id, checkpoint_json, timestamps_json FROM tasks WHERE status='running'").fetchall()
            for r in rows:
                cp = json.loads(r["checkpoint_json"] or "{}")
                cp["recovered_after_restart"] = True
                cp["recovered_at"] = now
                ts = json.loads(r["timestamps_json"] or "{}")
                ts["updated_at"] = now
                conn.execute(
                    "UPDATE tasks SET status='queued', checkpoint_json=?, timestamps_json=? WHERE task_id=?",
                    (json.dumps(cp), json.dumps(ts), r["task_id"]),
                )
                recovered.append(r["task_id"])
        return recovered

    # --- Projects ---
    def create_project(self, project_id: str, title: str, brief: str, stage_mode: str = "preview", settings: dict[str, Any] | None = None, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
        now = utc_now()
        with self._lock, self._connect() as conn:
            conn.execute(
                """INSERT INTO projects (project_id, title, brief, stage_mode, status, settings_json, metadata_json, human_approval_status, created_at, updated_at)
                   VALUES (?, ?, ?, ?, 'created', ?, ?, 'PENDING_OWNER_REVIEW', ?, ?)""",
                (project_id, title, brief, stage_mode, json.dumps(settings or {}), json.dumps(metadata or {}), now, now),
            )
        return self.get_project(project_id)  # type: ignore[return-value]

    def get_project(self, project_id: str) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM projects WHERE project_id=?", (project_id,)).fetchone()
        if not row:
            return None
        return self._row_to_project(row)

    def list_projects(self) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT * FROM projects ORDER BY created_at DESC").fetchall()
        return [self._row_to_project(r) for r in rows]

    def update_project(self, project_id: str, **fields: Any) -> dict[str, Any] | None:
        allowed = {"title", "brief", "stage_mode", "status", "human_approval_status"}
        sets: list[str] = ["updated_at=?"]
        vals: list[Any] = [utc_now()]
        for k, v in fields.items():
            if k in allowed:
                sets.append(f"{k}=?")
                vals.append(v)
            elif k == "settings":
                sets.append("settings_json=?")
                vals.append(json.dumps(v))
            elif k == "metadata":
                sets.append("metadata_json=?")
                vals.append(json.dumps(v))
        vals.append(project_id)
        with self._lock, self._connect() as conn:
            conn.execute(f"UPDATE projects SET {', '.join(sets)} WHERE project_id=?", vals)
        return self.get_project(project_id)

    def _row_to_project(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "project_id": row["project_id"],
            "title": row["title"],
            "brief": row["brief"],
            "stage_mode": row["stage_mode"],
            "status": row["status"],
            "settings": json.loads(row["settings_json"]),
            "metadata": json.loads(row["metadata_json"]),
            "human_approval_status": row["human_approval_status"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    # --- Tasks ---
    def save_task(self, task: dict[str, Any], max_retries: int = 2) -> dict[str, Any]:
        sig = stable_hash(
            {
                "project_id": task["project_id"],
                "shot_id": task["shot_id"],
                "agent_id": task["agent_id"],
                "input_versions": task["input_versions"],
                "settings": task["settings"],
            }
        )
        with self._lock, self._connect() as conn:
            conn.execute(
                """INSERT INTO tasks (
                    task_id, project_id, shot_id, agent_id, dependencies_json,
                    input_versions_json, settings_json, input_signature, status,
                    attempt, max_retries, timestamps_json, outputs_json, checksums_json,
                    evidence_json, error_json, checkpoint_json, progress_pct,
                    model_used, tool_used, duration_sec
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(task_id) DO UPDATE SET
                    dependencies_json=excluded.dependencies_json,
                    input_versions_json=excluded.input_versions_json,
                    settings_json=excluded.settings_json,
                    input_signature=excluded.input_signature,
                    status=excluded.status,
                    attempt=excluded.attempt,
                    timestamps_json=excluded.timestamps_json,
                    outputs_json=excluded.outputs_json,
                    checksums_json=excluded.checksums_json,
                    evidence_json=excluded.evidence_json,
                    error_json=excluded.error_json,
                    checkpoint_json=excluded.checkpoint_json,
                    progress_pct=excluded.progress_pct,
                    model_used=excluded.model_used,
                    tool_used=excluded.tool_used,
                    duration_sec=excluded.duration_sec
                """,
                (
                    task["task_id"],
                    task["project_id"],
                    task["shot_id"],
                    task["agent_id"],
                    json.dumps(task["dependencies"]),
                    json.dumps(task["input_versions"]),
                    json.dumps(task["settings"]),
                    sig,
                    task["status"],
                    int(task["attempt"]),
                    int(max_retries),
                    json.dumps(task["timestamps"]),
                    json.dumps(task["outputs"]),
                    json.dumps(task["checksums"]),
                    json.dumps(task["evidence"]),
                    json.dumps(task["error"]) if task["error"] is not None else None,
                    json.dumps(task.get("checkpoint", {})),
                    float(task.get("progress_pct", 0.0)),
                    task.get("model_used"),
                    task.get("tool_used"),
                    float(task.get("duration_sec", 0.0)),
                ),
            )
        return self.get_task(task["task_id"])  # type: ignore[return-value]

    def get_task(self, task_id: str) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM tasks WHERE task_id=?", (task_id,)).fetchone()
        return self._row_to_task(row) if row else None

    def find_completed_by_signature(self, project_id: str, shot_id: str, agent_id: str, input_versions: dict[str, str], settings: dict[str, Any]) -> dict[str, Any] | None:
        sig = stable_hash(
            {
                "project_id": project_id,
                "shot_id": shot_id,
                "agent_id": agent_id,
                "input_versions": input_versions,
                "settings": settings,
            }
        )
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM tasks WHERE input_signature=? AND status IN ('completed','approved') ORDER BY attempt DESC LIMIT 1",
                (sig,),
            ).fetchone()
        return self._row_to_task(row) if row else None

    def list_tasks(self, project_id: str | None = None, agent_id: str | None = None) -> list[dict[str, Any]]:
        q = "SELECT * FROM tasks WHERE 1=1"
        params: list[Any] = []
        if project_id:
            q += " AND project_id=?"
            params.append(project_id)
        if agent_id:
            q += " AND agent_id=?"
            params.append(agent_id)
        q += " ORDER BY rowid ASC"
        with self._lock, self._connect() as conn:
            rows = conn.execute(q, params).fetchall()
        return [self._row_to_task(r) for r in rows]

    def _row_to_task(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "project_id": row["project_id"],
            "shot_id": row["shot_id"],
            "task_id": row["task_id"],
            "agent_id": row["agent_id"],
            "dependencies": json.loads(row["dependencies_json"]),
            "input_versions": json.loads(row["input_versions_json"]),
            "settings": json.loads(row["settings_json"]),
            "input_signature": row["input_signature"],
            "status": row["status"],
            "attempt": row["attempt"],
            "max_retries": row["max_retries"],
            "timestamps": json.loads(row["timestamps_json"]),
            "outputs": json.loads(row["outputs_json"]),
            "checksums": json.loads(row["checksums_json"]),
            "evidence": json.loads(row["evidence_json"]),
            "error": json.loads(row["error_json"]) if row["error_json"] else None,
            "checkpoint": json.loads(row["checkpoint_json"] or "{}"),
            "progress_pct": row["progress_pct"],
            "model_used": row["model_used"],
            "tool_used": row["tool_used"],
            "duration_sec": row["duration_sec"],
        }

    # --- Asset Versions ---
    def register_asset_version(self, project_id: str, asset_key: str, path: str, sha256: str, kind: str, created_by_agent: str, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT COALESCE(MAX(version), 0) AS v FROM asset_versions WHERE project_id=? AND asset_key=?",
                (project_id, asset_key),
            ).fetchone()
            ver = int(row["v"]) + 1
            avid = f"{asset_key}@v{ver}"
            now = utc_now()
            conn.execute(
                """INSERT INTO asset_versions (asset_version_id, project_id, asset_key, version, path, sha256, kind, metadata_json, created_by_agent, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (avid, project_id, asset_key, ver, path, sha256, kind, json.dumps(metadata or {}), created_by_agent, now),
            )
            return {
                "asset_version_id": avid,
                "project_id": project_id,
                "asset_key": asset_key,
                "version": ver,
                "path": path,
                "sha256": sha256,
                "kind": kind,
                "metadata": metadata or {},
                "created_by_agent": created_by_agent,
                "created_at": now,
            }

    def list_assets(self, project_id: str | None = None) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            if project_id:
                rows = conn.execute("SELECT * FROM asset_versions WHERE project_id=? ORDER BY created_at DESC", (project_id,)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM asset_versions ORDER BY created_at DESC").fetchall()
        return [
            {
                "asset_version_id": r["asset_version_id"],
                "project_id": r["project_id"],
                "asset_key": r["asset_key"],
                "version": r["version"],
                "path": r["path"],
                "sha256": r["sha256"],
                "kind": r["kind"],
                "metadata": json.loads(r["metadata_json"]),
                "created_by_agent": r["created_by_agent"],
                "created_at": r["created_at"],
            }
            for r in rows
        ]

    # --- Shared Memory & Isolated Agent Context ---
    def set_shared_memory(self, project_id: str, key: str, value: Any, updated_by: str) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """INSERT INTO shared_memory (project_id, mem_key, value_json, updated_by, updated_at)
                   VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT(project_id, mem_key) DO UPDATE SET
                   value_json=excluded.value_json, updated_by=excluded.updated_by, updated_at=excluded.updated_at""",
                (project_id, key, json.dumps(value), updated_by, utc_now()),
            )

    def get_shared_memory(self, project_id: str) -> dict[str, Any]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT mem_key, value_json FROM shared_memory WHERE project_id=?", (project_id,)).fetchall()
        return {r["mem_key"]: json.loads(r["value_json"]) for r in rows}

    def set_agent_context(self, project_id: str, agent_id: str, context: dict[str, Any]) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """INSERT INTO agent_contexts (project_id, agent_id, context_json, updated_at)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT(project_id, agent_id) DO UPDATE SET
                   context_json=excluded.context_json, updated_at=excluded.updated_at""",
                (project_id, agent_id, json.dumps(context), utc_now()),
            )

    def get_agent_context(self, project_id: str, agent_id: str) -> dict[str, Any]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT context_json FROM agent_contexts WHERE project_id=? AND agent_id=?",
                (project_id, agent_id),
            ).fetchone()
        return json.loads(row["context_json"]) if row else {}

    # --- Events / Audit Log ---
    def log_event(self, event: dict[str, Any]) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """INSERT INTO events (event_type, project_id, task_id, agent_id, payload_json, timestamp)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    event["event_type"],
                    event.get("project_id"),
                    event.get("task_id"),
                    event.get("agent_id"),
                    json.dumps(event.get("payload", {})),
                    event["timestamp"],
                ),
            )

    def list_events(self, limit: int = 120, project_id: str | None = None) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            if project_id:
                rows = conn.execute(
                    "SELECT * FROM events WHERE project_id=? ORDER BY id DESC LIMIT ?", (project_id, limit)
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [
            {
                "id": r["id"],
                "event_type": r["event_type"],
                "project_id": r["project_id"],
                "task_id": r["task_id"],
                "agent_id": r["agent_id"],
                "payload": json.loads(r["payload_json"]),
                "timestamp": r["timestamp"],
            }
            for r in rows
        ]

    # --- Quality Reports & Repair Tickets ---
    def save_quality_report(self, report: dict[str, Any]) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """INSERT INTO quality_reports (report_id, project_id, shot_id, automated_status, human_approval_status, report_json, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(report_id) DO UPDATE SET
                   automated_status=excluded.automated_status,
                   human_approval_status=excluded.human_approval_status,
                   report_json=excluded.report_json""",
                (
                    report["report_id"],
                    report["project_id"],
                    report["shot_id"],
                    report["automated_status"],
                    report["human_approval_status"],
                    json.dumps(report),
                    report["inspected_at"],
                ),
            )

    def list_quality_reports(self, project_id: str | None = None) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            if project_id:
                rows = conn.execute("SELECT report_json FROM quality_reports WHERE project_id=? ORDER BY created_at DESC", (project_id,)).fetchall()
            else:
                rows = conn.execute("SELECT report_json FROM quality_reports ORDER BY created_at DESC").fetchall()
        return [json.loads(r["report_json"]) for r in rows]

    def save_repair_ticket(self, ticket: dict[str, Any]) -> None:
        now = utc_now()
        with self._lock, self._connect() as conn:
            conn.execute(
                """INSERT INTO repair_tickets (ticket_id, project_id, shot_id, task_id, defect_type, frame_numbers_json, status, resolution_json, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(ticket_id) DO UPDATE SET
                   status=excluded.status, resolution_json=excluded.resolution_json, updated_at=excluded.updated_at""",
                (
                    ticket["ticket_id"],
                    ticket["project_id"],
                    ticket["shot_id"],
                    ticket.get("task_id"),
                    ticket["defect_type"],
                    json.dumps(ticket.get("frame_numbers", [])),
                    ticket.get("status", "open"),
                    json.dumps(ticket.get("resolution")) if ticket.get("resolution") is not None else None,
                    ticket.get("created_at", now),
                    now,
                ),
            )

    def list_repair_tickets(self, project_id: str | None = None) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            if project_id:
                rows = conn.execute("SELECT * FROM repair_tickets WHERE project_id=? ORDER BY created_at DESC", (project_id,)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM repair_tickets ORDER BY created_at DESC").fetchall()
        return [
            {
                "ticket_id": r["ticket_id"],
                "project_id": r["project_id"],
                "shot_id": r["shot_id"],
                "task_id": r["task_id"],
                "defect_type": r["defect_type"],
                "frame_numbers": json.loads(r["frame_numbers_json"]),
                "status": r["status"],
                "resolution": json.loads(r["resolution_json"]) if r["resolution_json"] else None,
                "created_at": r["created_at"],
                "updated_at": r["updated_at"],
            }
            for r in rows
        ]

    # --- Evolution Records ---
    def save_evolution_record(self, record_id: str, record_type: str, category: str, summary: str, data: dict[str, Any], status: str = "recorded") -> dict[str, Any]:
        now = utc_now()
        with self._lock, self._connect() as conn:
            conn.execute(
                """INSERT INTO evolution_records (record_id, record_type, category, summary, data_json, status, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(record_id) DO UPDATE SET
                   summary=excluded.summary, data_json=excluded.data_json, status=excluded.status""",
                (record_id, record_type, category, summary, json.dumps(data), status, now),
            )
        return {
            "record_id": record_id,
            "record_type": record_type,
            "category": category,
            "summary": summary,
            "data": data,
            "status": status,
            "created_at": now,
        }

    def list_evolution_records(self, record_type: str | None = None) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            if record_type:
                rows = conn.execute("SELECT * FROM evolution_records WHERE record_type=? ORDER BY created_at DESC", (record_type,)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM evolution_records ORDER BY created_at DESC").fetchall()
        return [
            {
                "record_id": r["record_id"],
                "record_type": r["record_type"],
                "category": r["category"],
                "summary": r["summary"],
                "data": json.loads(r["data_json"]),
                "status": r["status"],
                "created_at": r["created_at"],
            }
            for r in rows
        ]

    # --- Acceptance Ledger ---
    def upsert_acceptance_item(self, item_id: str, category: str, title: str, status: str, detail: str = "", evidence: list[str] | None = None) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """INSERT INTO acceptance_ledger (item_id, category, title, status, detail, evidence_json, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(item_id) DO UPDATE SET
                   status=excluded.status, detail=excluded.detail, evidence_json=excluded.evidence_json, updated_at=excluded.updated_at""",
                (item_id, category, title, status, detail, json.dumps(evidence or []), utc_now()),
            )

    def list_acceptance_items(self) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT * FROM acceptance_ledger ORDER BY item_id ASC").fetchall()
        return [
            {
                "item_id": r["item_id"],
                "category": r["category"],
                "title": r["title"],
                "status": r["status"],
                "detail": r["detail"],
                "evidence": json.loads(r["evidence_json"]),
                "updated_at": r["updated_at"],
            }
            for r in rows
        ]
