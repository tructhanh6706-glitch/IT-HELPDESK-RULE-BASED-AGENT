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
                    status TEXT NOT NULL DEFAULT 'APPROVED',
                    source_ticket_ids_json TEXT NOT NULL DEFAULT '[]',
                    rejection_reason TEXT
                );
                CREATE TABLE IF NOT EXISTS ticket_history (
                    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ticket_id TEXT NOT NULL,
                    device_id TEXT NOT NULL,
                    strategy TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'COMPLETED',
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
            if "source_ticket_ids_json" not in fact_columns:
                connection.execute(
                    "ALTER TABLE reusable_facts ADD COLUMN source_ticket_ids_json TEXT NOT NULL DEFAULT '[]'"
                )
            if "rejection_reason" not in fact_columns:
                connection.execute(
                    "ALTER TABLE reusable_facts ADD COLUMN rejection_reason TEXT"
                )

            ticket_columns = {
                row["name"] for row in connection.execute("PRAGMA table_info(ticket_history)")
            }
            if "status" not in ticket_columns:
                connection.execute(
                    "ALTER TABLE ticket_history ADD COLUMN status TEXT NOT NULL DEFAULT 'COMPLETED'"
                )
                for row in connection.execute(
                    "SELECT run_id, result_json FROM ticket_history"
                ).fetchall():
                    try:
                        result_status = json.loads(row["result_json"]).get("status", "COMPLETED")
                    except (TypeError, AttributeError, json.JSONDecodeError):
                        result_status = "COMPLETED"
                    connection.execute(
                        "UPDATE ticket_history SET status = ? WHERE run_id = ?",
                        (result_status, row["run_id"]),
                    )

    def add_fact(self, expression: str) -> bool:
        """Store a new already-approved fact; intended only for trusted setup code."""
        with self._connection() as connection:
            cursor = connection.execute(
                "INSERT OR IGNORE INTO reusable_facts(fact, created_at, status) VALUES (?, ?, 'APPROVED')",
                (expression, _utc_now()),
            )
            return cursor.rowcount == 1

    @staticmethod
    def _submit_fact(connection: sqlite3.Connection, expression: str, ticket_id: str | None = None) -> bool:
        row = connection.execute(
            "SELECT status, source_ticket_ids_json FROM reusable_facts WHERE fact = ?",
            (expression,),
        ).fetchone()
        if row is None:
            sources = [ticket_id] if ticket_id else []
            connection.execute(
                """INSERT INTO reusable_facts
                   (fact, created_at, status, source_ticket_ids_json)
                   VALUES (?, ?, 'PENDING', ?)""",
                (expression, _utc_now(), json.dumps(sources)),
            )
            return True
        if row["status"] == "PENDING" and ticket_id:
            sources = json.loads(row["source_ticket_ids_json"] or "[]")
            if ticket_id not in sources:
                sources.append(ticket_id)
                connection.execute(
                    "UPDATE reusable_facts SET source_ticket_ids_json = ? WHERE fact = ?",
                    (json.dumps(sources), expression),
                )
        return False

    def submit_fact(self, expression: str, source_ticket_id: str | None = None) -> bool:
        """Save a validated fact as pending review; pending facts are not used by inference."""
        with self._connection() as connection:
            return self._submit_fact(connection, expression, source_ticket_id)

    def list_facts(self) -> list[str]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT fact FROM reusable_facts WHERE status = 'APPROVED' ORDER BY created_at, fact"
            ).fetchall()
        return [row["fact"] for row in rows]

    def list_pending_facts(self) -> list[dict[str, str]]:
        with self._connection() as connection:
            rows = connection.execute(
                """SELECT fact, created_at, source_ticket_ids_json FROM reusable_facts
                   WHERE status = 'PENDING' ORDER BY created_at, fact"""
            ).fetchall()
        return [
            {"fact": row["fact"], "created_at": row["created_at"],
             "source_ticket_ids": json.loads(row["source_ticket_ids_json"] or "[]")}
            for row in rows
        ]

    def list_managed_facts(self) -> list[dict[str, Any]]:
        with self._connection() as connection:
            rows = connection.execute(
                """SELECT fact, created_at, source_ticket_ids_json FROM reusable_facts
                   WHERE status = 'APPROVED' ORDER BY created_at, fact"""
            ).fetchall()
        return [
            {"fact": row["fact"], "created_at": row["created_at"],
             "source_ticket_ids": json.loads(row["source_ticket_ids_json"] or "[]")}
            for row in rows
        ]

    def list_rejected_facts(self) -> list[dict[str, Any]]:
        with self._connection() as connection:
            rows = connection.execute(
                """SELECT fact, created_at, source_ticket_ids_json, rejection_reason FROM reusable_facts
                   WHERE status = 'REJECTED' ORDER BY created_at, fact"""
            ).fetchall()
        return [
            {"fact": row["fact"], "created_at": row["created_at"],
             "source_ticket_ids": json.loads(row["source_ticket_ids_json"] or "[]"),
             "rejection_reason": row["rejection_reason"] or ""}
            for row in rows
        ]

    def list_submitted_facts(self) -> list[dict[str, Any]]:
        with self._connection() as connection:
            rows = connection.execute(
                """SELECT fact, created_at, status, source_ticket_ids_json, rejection_reason
                   FROM reusable_facts ORDER BY created_at DESC, fact"""
            ).fetchall()
        return [
            {"fact": row["fact"], "created_at": row["created_at"],
             "status": row["status"],
             "source_ticket_ids": json.loads(row["source_ticket_ids_json"] or "[]"),
             "rejection_reason": row["rejection_reason"] or ""}
            for row in rows
        ]

    def approve_fact(self, expression: str) -> bool:
        with self._connection() as connection:
            cursor = connection.execute(
                "UPDATE reusable_facts SET status = 'APPROVED' WHERE fact = ? AND status = 'PENDING'",
                (expression,),
            )
            return cursor.rowcount == 1

    def reject_fact(self, expression: str, reason: str) -> bool:
        reason = reason.strip()
        if not reason:
            raise ValueError("Nhập lý do từ chối trước khi xác nhận.")
        with self._connection() as connection:
            cursor = connection.execute(
                """UPDATE reusable_facts SET status = 'REJECTED', rejection_reason = ?
                   WHERE fact = ? AND status = 'PENDING'""",
                (reason, expression),
            )
            return cursor.rowcount == 1

    def remove_managed_fact(self, expression: str) -> bool:
        with self._connection() as connection:
            cursor = connection.execute(
                "DELETE FROM reusable_facts WHERE fact = ? AND status = 'APPROVED'",
                (expression,),
            )
            return cursor.rowcount == 1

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
                   (ticket_id, device_id, strategy, status, observations_json, result_json, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    result["ticket_id"],
                    result["device_id"],
                    result["strategy"],
                    result.get("status", "COMPLETED"),
                    json.dumps(result.get("observations", []), ensure_ascii=False),
                    json.dumps(result, ensure_ascii=False),
                    _utc_now(),
                ),
            )
            for expression in result.get("observations", []):
                self._submit_fact(connection, expression, result["ticket_id"])
            return int(cursor.lastrowid)

    @staticmethod
    def _next_ticket_number(connection: sqlite3.Connection) -> int:
        rows = connection.execute("SELECT ticket_id FROM ticket_history").fetchall()
        numbers = [
            int(row["ticket_id"][1:]) for row in rows
            if row["ticket_id"].startswith("T") and row["ticket_id"][1:].isdecimal()
        ]
        return max(numbers, default=0) + 1

    def next_ticket_id(self) -> str:
        with self._connection() as connection:
            return f"T{self._next_ticket_number(connection)}"

    def reserve_ticket_id(self, device_id: str, strategy: str) -> tuple[str, int]:
        timestamp = _utc_now()
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            ticket_id = f"T{self._next_ticket_number(connection)}"
            cursor = connection.execute(
                """INSERT INTO ticket_history
                   (ticket_id, device_id, strategy, status, observations_json, result_json, created_at)
                   VALUES (?, ?, ?, 'PROCESSING', '[]', '{}', ?)""",
                (ticket_id, device_id, strategy, timestamp),
            )
            return ticket_id, int(cursor.lastrowid)

    def complete_ticket(self, run_id: int, result: dict[str, Any], observations: list[str]) -> None:
        with self._connection() as connection:
            cursor = connection.execute(
                """UPDATE ticket_history SET device_id = ?, strategy = ?, status = ?,
                   observations_json = ?, result_json = ?, created_at = ?
                   WHERE run_id = ? AND ticket_id = ? AND status = 'PROCESSING'""",
                (result["device_id"], result.get("strategy", "backward"), result.get("status", "COMPLETED"),
                 json.dumps(observations, ensure_ascii=False), json.dumps(result, ensure_ascii=False),
                 _utc_now(), run_id, result["ticket_id"]),
            )
            if cursor.rowcount != 1:
                raise ValueError(f"Ticket history record {run_id} was not reserved.")
            for expression in observations:
                self._submit_fact(connection, expression, result["ticket_id"])

    def fail_ticket(self, run_id: int, message: str) -> None:
        with self._connection() as connection:
            connection.execute(
                """UPDATE ticket_history SET status = 'FAILED', result_json = ?, created_at = ?
                   WHERE run_id = ? AND status = 'PROCESSING'""",
                (json.dumps({"error": message}, ensure_ascii=False), _utc_now(), run_id),
            )

    def list_ticket_runs(self, limit: int | None = None) -> list[dict[str, Any]]:
        if limit is not None and limit < 1:
            raise ValueError("limit must be a positive integer.")
        with self._connection() as connection:
            query = "SELECT run_id, ticket_id, device_id, strategy, status, created_at FROM ticket_history ORDER BY run_id DESC"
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
            "status": row["status"],
            "observations": json.loads(row["observations_json"]),
            "created_at": row["created_at"],
            "result": json.loads(row["result_json"]),
        }

    def ticket_run_count(self) -> int:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT COUNT(*) AS count FROM ticket_history WHERE status NOT IN ('PROCESSING', 'FAILED')"
            ).fetchone()
        return int(row["count"])
