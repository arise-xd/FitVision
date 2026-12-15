import json
import sqlite3
from contextlib import closing
from time import time
from uuid import UUID

from fitvision_ml.config import DB_PATH
from fitvision_ml.schemas import AnalysisRequest


class TaskConflictError(ValueError):
    pass


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(DB_PATH)) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                analysis_id TEXT PRIMARY KEY NOT NULL,
                request_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'QUEUED',
                result_json TEXT,
                callback_delivered INTEGER NOT NULL DEFAULT 0,
                retry_at REAL NOT NULL DEFAULT 0,
                attempts INTEGER NOT NULL DEFAULT 0
            )
        """)
        connection.commit()


def save_task(task: AnalysisRequest) -> bool:
    with closing(sqlite3.connect(DB_PATH)) as connection:
        cursor = connection.execute(
            """
            INSERT INTO jobs (analysis_id, request_json)
            VALUES (?, ?)
            ON CONFLICT(analysis_id) DO NOTHING
            """,
            (str(task.analysisId), task.model_dump_json()),
        )
        if cursor.rowcount == 0:
            row = connection.execute(
                "SELECT request_json FROM jobs WHERE analysis_id = ?",
                (str(task.analysisId),),
            ).fetchone()

            existing_task = AnalysisRequest.model_validate_json(row[0])

            if (
                existing_task.exercise != task.exercise
                or existing_task.view != task.view
                or existing_task.trackedSide != task.trackedSide
            ):
                raise TaskConflictError("This analysisId is already in usage")

            # A duplicate may contain a fresh presigned URL for the same video
            connection.execute(
                "UPDATE jobs SET request_json = ? WHERE analysis_id = ? AND status = 'QUEUED'",
                (task.model_dump_json(), str(task.analysisId)),
            )

        connection.commit()
        return cursor.rowcount == 1


def claim_task() -> AnalysisRequest | None:
    with closing(sqlite3.connect(DB_PATH)) as connection:
        connection.execute("BEGIN IMMEDIATE")

        row = connection.execute(
            """
            SELECT analysis_id, request_json
            FROM jobs
            WHERE status = 'QUEUED' AND retry_at <= ?
            ORDER BY rowid
            LIMIT 1
            """,
            (time(),),
        ).fetchone()

        if row is None:
            return None

        task = AnalysisRequest.model_validate_json(row[1])

        connection.execute(
            "UPDATE jobs SET status = 'PROCESSING' WHERE analysis_id = ?",
            (row[0],),
        )
        connection.commit()

        return task


def save_result(analysis_id: UUID, result: dict) -> None:
    result_json = json.dumps(
        {
            "status": "DONE",
            "repetitionCount": result["repetitionCount"],
            "repetitions": [
                {key: round(rep[key]) for key in ("startMs", "bottomMs", "endMs")}
                for rep in result["repetitions"]
            ],
        },
        ensure_ascii=False,
        allow_nan=False,
    )

    with closing(sqlite3.connect(DB_PATH)) as connection:
        cursor = connection.execute(
            """
            UPDATE jobs
            SET status = 'DONE', result_json = ?, callback_delivered = 0, attempts = 0, retry_at = 0
            WHERE analysis_id = ? AND status = 'PROCESSING'
            """,
            (result_json, str(analysis_id)),
        )

        if cursor.rowcount != 1:
            raise TaskConflictError("Task not found or not in PROCESSING state")

        connection.commit()


def save_error(analysis_id: UUID, code: str, message: str) -> None:
    result_json = json.dumps(
        {
            "status": "FAILED",
            "error": {"code": code, "message": message},
        },
        ensure_ascii=False,
    )

    with closing(sqlite3.connect(DB_PATH)) as connection:
        cursor = connection.execute(
            """
            UPDATE jobs
            SET status = 'FAILED', result_json = ?, callback_delivered = 0, attempts = 0, retry_at = 0
            WHERE analysis_id = ? AND status = 'PROCESSING'
            """,
            (result_json, str(analysis_id)),
        )

        if cursor.rowcount != 1:
            raise TaskConflictError("Task not found or not in PROCESSING state")

        connection.commit()


def recover_tasks() -> None:
    with closing(sqlite3.connect(DB_PATH)) as connection:
        connection.execute("UPDATE jobs SET status = 'QUEUED' WHERE status = 'PROCESSING'")
        connection.commit()


def retry_download(analysis_id: UUID) -> bool:
    with closing(sqlite3.connect(DB_PATH)) as connection:
        cursor = connection.execute(
            """
            UPDATE jobs
            SET status = 'QUEUED', retry_at = ? + 5 * (attempts + 1), attempts = attempts + 1
            WHERE analysis_id = ? AND status = 'PROCESSING' AND attempts < 2
            """,
            (time(), str(analysis_id)),
        )
        connection.commit()
        return cursor.rowcount == 1


def pending_callback() -> tuple[UUID, dict, int] | None:
    with closing(sqlite3.connect(DB_PATH)) as connection:
        row = connection.execute(
            """
            SELECT analysis_id, result_json, attempts FROM jobs
            WHERE status IN ('DONE', 'FAILED') AND callback_delivered = 0 AND retry_at <= ?
            ORDER BY retry_at, rowid LIMIT 1
            """,
            (time(),),
        ).fetchone()
        if row is None:
            return None
        return UUID(row[0]), json.loads(row[1]), row[2]


def record_delivery(analysis_id: UUID, *, retry_after: int | None = None) -> None:
    delivered = retry_after is None
    retry_at = 0 if retry_after is None else time() + retry_after
    with closing(sqlite3.connect(DB_PATH)) as connection:
        connection.execute(
            """
            UPDATE jobs
            SET callback_delivered = ?, retry_at = ?, attempts = attempts + 1
            WHERE analysis_id = ? AND callback_delivered = 0 AND status IN ('DONE', 'FAILED')
            """,
            (delivered, retry_at, str(analysis_id)),
        )
        connection.commit()
