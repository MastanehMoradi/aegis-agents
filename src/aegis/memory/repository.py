
import json
import sqlite3

from pathlib import Path

from src.aegis.memory.models import IncidentMemory


class IncidentMemoryRepository:
    def __init__(self, db_path: str = "aegis_memory.db"):
        self.db_path = db_path

        # Ensure the parent directory exists.
        Path(db_path).parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self._initialize_database()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize_database(self) -> None:
        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS incident_memory (
                    incident_id TEXT PRIMARY KEY,
                    service_name TEXT NOT NULL,
                    symptoms_json TEXT NOT NULL,
                    evidence_json TEXT NOT NULL,
                    suspected_root_cause TEXT NOT NULL,
                    resolution TEXT NOT NULL,
                    outcome TEXT NOT NULL
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_incident_memory_service
                ON incident_memory(service_name)
            """)

    def save(self, memory: IncidentMemory) -> None:
        with self._connect() as connection:
            connection.execute("""
                INSERT INTO incident_memory (
                    incident_id,
                    service_name,
                    symptoms_json,
                    evidence_json,
                    suspected_root_cause,
                    resolution,
                    outcome
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(incident_id) DO UPDATE SET
                    service_name = excluded.service_name,
                    symptoms_json = excluded.symptoms_json,
                    evidence_json = excluded.evidence_json,
                    suspected_root_cause =
                        excluded.suspected_root_cause,
                    resolution = excluded.resolution,
                    outcome = excluded.outcome
            """, (
                memory.incident_id,
                memory.service_name,
                json.dumps(memory.symptoms),
                json.dumps(memory.evidence),
                memory.suspected_root_cause,
                memory.resolution,
                memory.outcome,
            ))

    def get(
        self,
        incident_id: str,
    ) -> IncidentMemory | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT * FROM incident_memory
                WHERE incident_id = ?
                """,
                (incident_id,),
            ).fetchone()

        if row is None:
            return None

        return IncidentMemory(
            incident_id=row["incident_id"],
            service_name=row["service_name"],
            symptoms=json.loads(row["symptoms_json"]),
            evidence=json.loads(row["evidence_json"]),
            suspected_root_cause=row[
                "suspected_root_cause"
            ],
            resolution=row["resolution"],
            outcome=row["outcome"],
        )

    def find_by_service(
        self,
        service_name: str,
        limit: int = 5,
    ) -> list[IncidentMemory]:
        if not 1 <= limit <= 100:
            raise ValueError("limit must be between 1 and 100")

        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT * FROM incident_memory
                WHERE service_name = ?
                ORDER BY incident_id DESC
                LIMIT ?
                """,
                (service_name, limit),
            ).fetchall()

        return [
            IncidentMemory(
                incident_id=row["incident_id"],
                service_name=row["service_name"],
                symptoms=json.loads(row["symptoms_json"]),
                evidence=json.loads(row["evidence_json"]),
                suspected_root_cause=row[
                    "suspected_root_cause"
                ],
                resolution=row["resolution"],
                outcome=row["outcome"],
            )
            for row in rows
        ]
