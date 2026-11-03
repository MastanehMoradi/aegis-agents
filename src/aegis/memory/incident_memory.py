import json
import sqlite3

from aegis.memory.models import IncidentMemory


class IncidentMemoryStore:

    def __init__(self, database_path: str):
        self.database_path = database_path
        self._initialize()

    def _connect(self):
        return sqlite3.connect(self.database_path)

    def _initialize(self):

        with self._connect() as connection:

            connection.execute("""
                CREATE TABLE IF NOT EXISTS incident_memory (
                    incident_id TEXT PRIMARY KEY,
                    service_name TEXT NOT NULL,
                    memory_json TEXT NOT NULL,
                    resolved_at TEXT NOT NULL
                )
            """)

    def save(self, memory: IncidentMemory):

        serialized = memory.model_dump_json()

        with self._connect() as connection:

            connection.execute("""
                INSERT INTO incident_memory (
                    incident_id,
                    service_name,
                    memory_json,
                    resolved_at
                )
                VALUES (?, ?, ?, ?)
                ON CONFLICT(incident_id)
                DO UPDATE SET
                    service_name = excluded.service_name,
                    memory_json = excluded.memory_json,
                    resolved_at = excluded.resolved_at
            """, (
                memory.incident_id,
                memory.service_name,
                serialized,
                memory.resolved_at.isoformat(),
            ))

    def get(self, incident_id: str):

        with self._connect() as connection:

            row = connection.execute("""
                SELECT memory_json
                FROM incident_memory
                WHERE incident_id = ?
            """, (incident_id,)).fetchone()

        if row is None:
            return None

        return IncidentMemory.model_validate_json(row[0])

    def list_by_service(
        self,
        service_name: str,
        limit: int = 10,
    ):

        with self._connect() as connection:

            rows = connection.execute("""
                SELECT memory_json
                FROM incident_memory
                WHERE service_name = ?
                ORDER BY resolved_at DESC
                LIMIT ?
            """, (service_name, limit)).fetchall()

        return [
            IncidentMemory.model_validate_json(row[0])
            for row in rows
        ]

# In production iy should be vector-based search for better accuracy
    def search_by_symptoms(
        self,
        service_name: str,
        symptoms: list[str],
        limit: int = 5,
    ):
        candidates = self.list_by_service(
            service_name,
            limit=100,
        )

        query_words = {
            word.lower()
            for symptom in symptoms
            for word in symptom.split()
        }

        scored = []

        for memory in candidates:

            historical_words = {
                word.lower()
                for item in (
                    memory.symptoms
                    + memory.evidence
                    + [memory.root_cause]
                )
                for word in item.split()
            }

            if not query_words:
                score = 0.0
            else:
                score = (
                    len(query_words & historical_words)
                    / len(query_words)
                )

            scored.append((score, memory))

        scored.sort(
            key=lambda item: item[0],
            reverse=True,
        )

        return [
            {
                "similarity": score,
                "memory": memory,
            }
            for score, memory in scored[:limit]
            if score > 0
        ]