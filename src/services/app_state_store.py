"""SQLite persistence for Streamlit ticket runs and reusable user facts."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


class AppStateStore:
    """Persist GUI data locally without adding a third-party database dependency."""

    def __init__(self, database_path: str | Path):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _connection(self):
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self._connection() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS reusable_facts (
                    fact TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'APPROVED'
                );
                CREATE TABLE IF NOT EXISTS ticket_history (
                    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ticket_id TEXT NOT NULL,
                    device_id TEXT NOT NULL,
                    strategy TEXT NOT NULL,
                    observations_json TEXT NOT NULL,
                    result_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_ticket_history_created
                    ON ticket_history(run_id DESC);
                """
            )

            # Existing GUI facts were already active in the KB. Preserve them as approved.
            fact_columns = {
                row["name"] for row in connection.execute("PRAGMA table_info(reusable_facts)")
            }
            if "status" not in fact_columns:
                connection.execute(
                    "ALTER TABLE reusable_facts ADD COLUMN status TEXT NOT NULL DEFAULT 'APPROVED'"
                )

    def add_fact(self, expression: str) -> bool:
        """Store an approved fact; intended for trusted setup and migration code."""
        with self._connection() as connection:
            cursor = connection.execute(
                "INSERT OR IGNORE INTO reusable_facts(fact, created_at, status) VALUES (?, ?, 'APPROVED')",
                (expression, _utc_now()),
            )
            return cursor.rowcount == 1

    def submit_fact(self, expression: str) -> bool:
        """Save a validated fact as pending review; pending facts are not used by inference."""
        with self._connection() as connection:
            cursor = connection.execute(
                "INSERT OR IGNORE INTO reusable_facts(fact, created_at, status) VALUES (?, ?, 'PENDING')",
                (expression, _utc_now()),
            )
            return cursor.rowcount == 1

    def list_facts(self) -> list[str]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT fact FROM reusable_facts WHERE status = 'APPROVED' ORDER BY created_at, fact"
            ).fetchall()
        return [row["fact"] for row in rows]

    def list_pending_facts(self) -> list[dict[str, str]]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT fact, created_at FROM reusable_facts WHERE status = 'PENDING' ORDER BY created_at, fact"
            ).fetchall()
        return [dict(row) for row in rows]

    def fact_status_counts(self) -> dict[str, int]:
        """Return total fact submissions and counts by review status."""
        with self._connection() as connection:
            row = connection.execute(
                """SELECT COUNT(*) AS total,
                          COUNT(CASE WHEN status = 'APPROVED' THEN 1 END) AS approved,
                          COUNT(CASE WHEN status = 'PENDING' THEN 1 END) AS pending,
                          COUNT(CASE WHEN status = 'REJECTED' THEN 1 END) AS rejected
                   FROM reusable_facts"""
            ).fetchone()
        return {key: int(row[key]) for key in ("total", "approved", "pending", "rejected")}

    def save_ticket_run(self, result: dict[str, Any]) -> int:
        """Save the complete triage result and return its persistent history ID."""
        with self._connection() as connection:
            cursor = connection.execute(
                """INSERT INTO ticket_history
                   (ticket_id, device_id, strategy, observations_json, result_json, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    result["ticket_id"],
                    result["device_id"],
                    result["strategy"],
                    json.dumps(result.get("observations", []), ensure_ascii=False),
                    json.dumps(result, ensure_ascii=False),
                    _utc_now(),
                ),
            )
            return int(cursor.lastrowid)

    def list_ticket_runs(self, limit: int | None = None) -> list[dict[str, Any]]:
        if limit is not None and limit < 1:
            raise ValueError("limit must be a positive integer.")
        with self._connection() as connection:
            query = "SELECT run_id, ticket_id, device_id, strategy, created_at FROM ticket_history ORDER BY run_id DESC"
            rows = connection.execute(query).fetchall() if limit is None else connection.execute(
                query + " LIMIT ?", (limit,)
            ).fetchall()
        return [dict(row) for row in rows]

    def get_ticket_run(self, run_id: int) -> dict[str, Any] | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM ticket_history WHERE run_id = ?", (run_id,)
            ).fetchone()
        if row is None:
            return None
        return {
            "run_id": row["run_id"],
            "ticket_id": row["ticket_id"],
            "device_id": row["device_id"],
            "strategy": row["strategy"],
            "observations": json.loads(row["observations_json"]),
            "created_at": row["created_at"],
            "result": json.loads(row["result_json"]),
        }

    def ticket_run_count(self) -> int:
        with self._connection() as connection:
            row = connection.execute("SELECT COUNT(*) AS count FROM ticket_history").fetchone()
        return int(row["count"])
