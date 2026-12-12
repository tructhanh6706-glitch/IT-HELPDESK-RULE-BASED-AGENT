"""Persist ticket history separately from explicitly approved reusable facts."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator


class TicketHistoryStore:
    """SQLite-backed ticket history and manually approved facts for the working KB."""

    def __init__(self, database_path: str | Path):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS ticket_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ticket_id TEXT NOT NULL,
                    device_id TEXT NOT NULL,
                    strategy TEXT NOT NULL,
                    status TEXT NOT NULL,
                    observations_json TEXT NOT NULL,
                    result_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )"""
            )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS knowledge_facts (
                    expression TEXT PRIMARY KEY,
                    source_ticket_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    approved INTEGER NOT NULL DEFAULT 1
                )"""
            )
            connection.execute(
                "CREATE TABLE IF NOT EXISTS app_migrations "
                "(version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)"
            )
            columns = {
                row[1] for row in connection.execute("PRAGMA table_info(knowledge_facts)")
            }
            if "approved" not in columns:
                connection.execute(
                    "ALTER TABLE knowledge_facts ADD COLUMN approved INTEGER NOT NULL DEFAULT 1"
                )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_ticket_history_created_at "
                "ON ticket_history(created_at DESC)"
            )
            migrated = connection.execute(
                "SELECT 1 FROM app_migrations WHERE version = 1"
            ).fetchone()
            if not migrated:
                # Older versions promoted every ticket observation automatically.
                # Preserve those entries as candidates until a person approves them.
                for row in connection.execute(
                    "SELECT ticket_id, observations_json FROM ticket_history"
                ).fetchall():
                    for expression in json.loads(row["observations_json"] or "[]"):
                        connection.execute(
                            "UPDATE knowledge_facts SET approved = 0 "
                            "WHERE source_ticket_id = ? AND expression = ?",
                            (row["ticket_id"], expression),
                        )
                connection.execute(
                    "INSERT INTO app_migrations (version, applied_at) VALUES (1, ?)",
                    (datetime.now(timezone.utc).isoformat(timespec="seconds"),),
                )

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def list_facts(self) -> list[str]:
        """Return only reusable facts that a user has explicitly approved."""
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT expression FROM knowledge_facts WHERE approved = 1 ORDER BY rowid"
            ).fetchall()
        return [row["expression"] for row in rows]

    def list_managed_facts(self) -> list[dict]:
        """Return approved reusable facts with their source and timestamp."""
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT expression, source_ticket_id, created_at "
                "FROM knowledge_facts WHERE approved = 1 ORDER BY rowid"
            ).fetchall()
        return [dict(row) for row in rows]

    def pending_ticket_observations(self, limit: int = 500) -> list[dict]:
        """Return observations captured in ticket history that are not approved."""
        records = self.recent_tickets(limit)
        with self._connect() as connection:
            approved = {
                row["expression"]
                for row in connection.execute(
                    "SELECT expression FROM knowledge_facts WHERE approved = 1"
                ).fetchall()
            }
        candidates_by_expression: dict[str, dict] = {}
        for record in reversed(records):
            for expression in record["observations"]:
                if expression not in approved:
                    candidate = candidates_by_expression.setdefault(expression, {
                        "expression": expression,
                        "device_id": record["device_id"],
                        "sources": [],
                    })
                    candidate["sources"].append({
                        "ticket_id": record["ticket_id"],
                        "created_at": record["created_at"],
                    })
        return list(candidates_by_expression.values())

    def approve_ticket_observation(self, expression: str, source_ticket_id: str) -> None:
        """Promote one reviewed ticket observation into the reusable local KB."""
        timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as connection:
            row = connection.execute(
                "SELECT observations_json FROM ticket_history WHERE ticket_id = ? LIMIT 1",
                (source_ticket_id,),
            ).fetchone()
            if row is None or expression not in json.loads(row["observations_json"] or "[]"):
                raise ValueError("Không tìm thấy observation này trong ticket nguồn.")
            connection.execute(
                """INSERT INTO knowledge_facts
                   (expression, source_ticket_id, created_at, approved)
                   VALUES (?, ?, ?, 1)
                   ON CONFLICT(expression) DO UPDATE SET
                       source_ticket_id = excluded.source_ticket_id,
                       created_at = excluded.created_at,
                       approved = 1""",
                (expression, source_ticket_id, timestamp),
            )

    def add_manual_fact(self, expression: str) -> None:
        """Add an explicitly entered, already reviewed reusable fact."""
        timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as connection:
            connection.execute(
                """INSERT INTO knowledge_facts
                   (expression, source_ticket_id, created_at, approved)
                   VALUES (?, 'MANUAL', ?, 1)
                   ON CONFLICT(expression) DO UPDATE SET
                       source_ticket_id = 'MANUAL', created_at = excluded.created_at,
                       approved = 1""",
                (expression, timestamp),
            )

    def remove_managed_fact(self, expression: str) -> None:
        """Remove a locally managed fact without touching ticket history."""
        with self._connect() as connection:
            connection.execute(
                "DELETE FROM knowledge_facts WHERE expression = ?", (expression,)
            )

    @staticmethod
    def _next_ticket_number(connection: sqlite3.Connection) -> int:
        rows = connection.execute("SELECT ticket_id FROM ticket_history").fetchall()
        numbers = [
            int(str(row["ticket_id"])[1:])
            for row in rows
            if str(row["ticket_id"]).startswith("T")
            and str(row["ticket_id"])[1:].isdecimal()
        ]
        return max(numbers, default=0) + 1

    def next_ticket_id(self) -> str:
        """Preview the next ID without consuming it."""
        with self._connect() as connection:
            return f"T{self._next_ticket_number(connection)}"

    def reserve_ticket_id(self, device_id: str, strategy: str) -> tuple[str, int]:
        """Atomically create a pending ticket and allocate its T-prefixed ID."""
        timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            ticket_id = f"T{self._next_ticket_number(connection)}"
            cursor = connection.execute(
                """INSERT INTO ticket_history
                   (ticket_id, device_id, strategy, status, observations_json,
                    result_json, created_at)
                   VALUES (?, ?, ?, 'PROCESSING', '[]', '{}', ?)""",
                (ticket_id, device_id, strategy, timestamp),
            )
            return ticket_id, int(cursor.lastrowid)

    def complete_ticket(self, record_id: int, result: dict, submitted_observations: list[str]) -> None:
        """Persist a completed result; observations stay scoped to ticket history."""
        timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        ticket_id = str(result["ticket_id"])
        with self._connect() as connection:
            updated = connection.execute(
                """UPDATE ticket_history SET device_id = ?, strategy = ?, status = ?,
                          observations_json = ?, result_json = ?, created_at = ?
                   WHERE id = ? AND ticket_id = ?""",
                (
                    str(result["device_id"]),
                    str(result.get("strategy", "backward")),
                    str(result.get("status", "UNKNOWN")),
                    json.dumps(submitted_observations, ensure_ascii=False),
                    json.dumps(result, ensure_ascii=False),
                    timestamp,
                    record_id,
                    ticket_id,
                ),
            )
            if updated.rowcount != 1:
                raise ValueError(f"Ticket history record {record_id} was not reserved.")

    def fail_ticket(self, record_id: int, message: str) -> None:
        """Keep the allocated ID visible in history if analysis fails."""
        with self._connect() as connection:
            connection.execute(
                """UPDATE ticket_history SET status = 'FAILED', result_json = ?
                   WHERE id = ? AND status = 'PROCESSING'""",
                (json.dumps({"error": message}, ensure_ascii=False), record_id),
            )

    def count_tickets(self) -> int:
        with self._connect() as connection:
            row = connection.execute("SELECT COUNT(*) AS total FROM ticket_history").fetchone()
        return int(row["total"])

    def recent_tickets(self, limit: int = 100) -> list[dict]:
        safe_limit = max(1, min(int(limit), 500))
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT id, ticket_id, device_id, strategy, status,
                          observations_json, result_json, created_at
                   FROM ticket_history ORDER BY id DESC LIMIT ?""",
                (safe_limit,),
            ).fetchall()
        return [
            {
                "id": int(row["id"]),
                "ticket_id": row["ticket_id"],
                "device_id": row["device_id"],
                "strategy": row["strategy"],
                "status": row["status"],
                "observations": json.loads(row["observations_json"]),
                "result": json.loads(row["result_json"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]
