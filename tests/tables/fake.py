from __future__ import annotations

import sqlalchemy as sa
from pydantic import BaseModel, ConfigDict


TIMESTAMP = "2026-06-25T17:01:00Z"


class FakeRun(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: int
    folder_name: str
    source_path: str
    folder_created_at: str
    size_bytes: int
    status: str
    first_seen_at: str
    last_seen_at: str
    updated_at: str


class FakeJob(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: int
    job_type: str
    state: str
    run_id: int | None
    queued_at: str
    started_at: str | None
    finished_at: str | None
    error_type: str | None
    error_message: str | None
    created_at: str
    updated_at: str


def fake_run(
    connection: sa.Connection,
    folder_name: str,
    *,
    source_path: str | None = None,
    folder_created_at: str = "2026-06-25T17:00:00Z",
    size_bytes: int = 100,
    status: str = "new",
    first_seen_at: str = TIMESTAMP,
    last_seen_at: str = TIMESTAMP,
    updated_at: str = TIMESTAMP,
) -> FakeRun:
    from nextseq_transfer.tables import runs

    values = {
        "folder_name": folder_name,
        "source_path": source_path or f"/source/{folder_name}",
        "folder_created_at": folder_created_at,
        "size_bytes": size_bytes,
        "status": status,
        "first_seen_at": first_seen_at,
        "last_seen_at": last_seen_at,
        "updated_at": updated_at,
    }
    result = connection.execute(runs.insert().values(**values))

    return FakeRun(id=result.inserted_primary_key[0], **values)


def fake_job(
    connection: sa.Connection,
    job_type: str,
    state: str,
    *,
    run: FakeRun | None = None,
    queued_at: str = TIMESTAMP,
    started_at: str | None = None,
    finished_at: str | None = None,
    error_type: str | None = None,
    error_message: str | None = None,
    created_at: str = TIMESTAMP,
    updated_at: str = TIMESTAMP,
) -> FakeJob:
    from nextseq_transfer.tables import jobs

    values = {
        "job_type": job_type,
        "state": state,
        "run_id": None if run is None else run.id,
        "queued_at": queued_at,
        "started_at": started_at,
        "finished_at": finished_at,
        "error_type": error_type or ("RuntimeError" if error_message is not None else None),
        "error_message": error_message,
        "created_at": created_at,
        "updated_at": updated_at,
    }
    result = connection.execute(jobs.insert().values(**values))

    return FakeJob(id=result.inserted_primary_key[0], **values)
