"""SQLite store of resolved incidents, scoped by tenant."""

import re
import sqlite3
import threading
from pathlib import Path

from aegis.memory.models import IncidentMemory

_WORD = re.compile(r"[a-z0-9]+")


def _words(text: str) -> set[str]:
    return set(_WORD.findall(text.lower()))


class IncidentMemoryStore:

    def __init__(self, database_path: str | Path = ":memory:"):
        if str(database_path) != ":memory:":
            Path(database_path).parent.mkdir(parents=True, exist_ok=True)

        self._connection = sqlite3.connect(str(database_path), check_same_thread=False)
        self._lock = threading.Lock()

        with self._lock, self._connection:
            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS incident_memory (
                    tenant_id TEXT NOT NULL,
                    incident_id TEXT NOT NULL,
                    service_name TEXT NOT NULL,
                    memory_json TEXT NOT NULL,
                    resolved_at TEXT NOT NULL,
                    PRIMARY KEY (tenant_id, incident_id)
                )
                """
            )

    def save(self, memory: IncidentMemory) -> None:
        with self._lock, self._connection:
            self._connection.execute(
                """
                INSERT INTO incident_memory
                    (tenant_id, incident_id, service_name, memory_json, resolved_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT (tenant_id, incident_id) DO UPDATE SET
                    service_name = excluded.service_name,
                    memory_json = excluded.memory_json,
                    resolved_at = excluded.resolved_at
                """,
                (
                    memory.tenant_id,
                    memory.incident_id,
                    memory.service_name,
                    memory.model_dump_json(),
                    memory.resolved_at.isoformat(),
                ),
            )

    def get(self, tenant_id: str, incident_id: str) -> IncidentMemory | None:
        with self._lock:
            row = self._connection.execute(
                "SELECT memory_json FROM incident_memory WHERE tenant_id = ? AND incident_id = ?",
                (tenant_id, incident_id),
            ).fetchone()

        return IncidentMemory.model_validate_json(row[0]) if row else None

    def list_by_service(
        self,
        tenant_id: str,
        service_name: str,
        limit: int = 100,
    ) -> list[IncidentMemory]:
        with self._lock:
            rows = self._connection.execute(
                """
                SELECT memory_json FROM incident_memory
                WHERE tenant_id = ? AND service_name = ?
                ORDER BY resolved_at DESC
                LIMIT ?
                """,
                (tenant_id, service_name, limit),
            ).fetchall()

        return [IncidentMemory.model_validate_json(row[0]) for row in rows]

    def search(
        self,
        tenant_id: str,
        service_name: str,
        query: str,
        limit: int = 5,
    ) -> list[tuple[float, IncidentMemory]]:
        """Keyword-overlap search; swap for vector search when memories grow."""
        query_words = _words(query)
        if not query_words:
            return []

        scored = []
        for memory in self.list_by_service(tenant_id, service_name):
            memory_words = _words(
                " ".join([*memory.symptoms, *memory.evidence, memory.root_cause])
            )
            score = len(query_words & memory_words) / len(query_words)
            if score > 0:
                scored.append((score, memory))

        scored.sort(key=lambda item: item[0], reverse=True)
        return scored[:limit]

    def close(self) -> None:
        self._connection.close()
