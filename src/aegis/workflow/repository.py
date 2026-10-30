import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from src.aegis.workflow.models import WorkflowRecord


class WorkflowRepository:
    def __init__(self, db_path: str = "aegis_workflows.db") -> None:
        self._db_path = str(Path(db_path))

        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS workflows (
                    workflow_id TEXT PRIMARY KEY,
                    payload TEXT NOT NULL,
                    version INTEGER NOT NULL
                )
            """)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(
            self._db_path,
            timeout=10,
        )
        connection.row_factory = sqlite3.Row
        return connection

    def create(self, record: WorkflowRecord) -> WorkflowRecord:
        payload = record.model_dump(mode="json")

        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO workflows (
                    workflow_id, payload, version
                ) VALUES (?, ?, ?)
                """,
                (
                    record.workflow_id,
                    json.dumps(payload),
                    record.version,
                ),
            )

        return record

    def get(self, workflow_id: str) -> WorkflowRecord:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT payload
                FROM workflows
                WHERE workflow_id = ?
                """,
                (workflow_id,),
            ).fetchone()

        if row is None:
            raise ValueError(
                f"Workflow '{workflow_id}' not found."
            )

        return WorkflowRecord.model_validate(
            json.loads(row["payload"])
        )

    def save(
        self,
        record: WorkflowRecord,
        *,
        expected_version: int,
    ) -> WorkflowRecord:
        updated = record.model_copy(
            update={
                "version": expected_version + 1,
                "updated_at": datetime.now(timezone.utc),
            }
        )

        payload = json.dumps(updated.model_dump(mode="json"))

        with self._connect() as connection:
            cursor = connection.execute(
                """
                UPDATE workflows
                SET payload = ?, version = ?
                WHERE workflow_id = ? AND version = ?
                """,
                (
                    payload,
                    updated.version,
                    updated.workflow_id,
                    expected_version,
                ),
            )

            if cursor.rowcount != 1:
                raise RuntimeError(
                    "Workflow changed concurrently. Reload before updating."
                )

        return updated

    def list_awaiting_approval(self) -> list[WorkflowRecord]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT payload FROM workflows"
            ).fetchall()

        records = [
            WorkflowRecord.model_validate(json.loads(row["payload"]))
            for row in rows
        ]

        return [
            record for record in records
            if record.status == "awaiting_approval"
        ]