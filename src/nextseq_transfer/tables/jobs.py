from __future__ import annotations

import sqlalchemy as sa

from .metadata import metadata
from .runs import runs


JOB_TYPES = (
    "discover",
    "move",
    "delete",
)

JOB_STATES = (
    "waiting",
    "running",
    "complete",
    "error",
)

DELETE_REQUIRES_COMPLETED_MOVE_TRIGGER = "trg_jobs_delete_requires_completed_move"


jobs = sa.Table(
    "jobs",
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True),
    sa.Column("job_type", sa.Text(), nullable=False),
    sa.Column("state", sa.Text(), nullable=False),
    sa.Column("run_id", sa.Integer(), nullable=True),
    sa.Column("queued_at", sa.Text(), nullable=False),
    sa.Column("started_at", sa.Text(), nullable=True),
    sa.Column("finished_at", sa.Text(), nullable=True),
    sa.Column("error_type", sa.Text(), nullable=True),
    sa.Column("error_message", sa.Text(), nullable=True),
    sa.Column("created_at", sa.Text(), nullable=False),
    sa.Column("updated_at", sa.Text(), nullable=False),
    sa.CheckConstraint(
        "job_type IN ('discover', 'move', 'delete')",
        name="ck_jobs_job_type",
    ),
    sa.CheckConstraint(
        "state IN ('waiting', 'running', 'complete', 'error')",
        name="ck_jobs_state",
    ),
    sa.CheckConstraint(
        "job_type = 'discover' OR run_id IS NOT NULL",
        name="ck_jobs_folder_required_for_folder_jobs",
    ),
    sa.CheckConstraint(
        "job_type != 'discover' OR run_id IS NULL",
        name="ck_jobs_discover_has_no_folder",
    ),
    sa.CheckConstraint(
        "state != 'running' OR started_at IS NOT NULL",
        name="ck_jobs_running_requires_started_at",
    ),
    sa.CheckConstraint(
        "state NOT IN ('complete', 'error') OR finished_at IS NOT NULL",
        name="ck_jobs_terminal_requires_finished_at",
    ),
    sa.CheckConstraint(
        "state != 'error' OR error_message IS NOT NULL",
        name="ck_jobs_error_requires_error_message",
    ),
    sa.ForeignKeyConstraint(
        ["run_id"],
        [runs.c.id],
        name="fk_jobs_run_id_runs",
        ondelete="RESTRICT",
    ),
    sqlite_autoincrement=True,
)

sa.Index("idx_jobs_state", jobs.c.state)
sa.Index("idx_jobs_type_state", jobs.c.job_type, jobs.c.state)
sa.Index("idx_jobs_run_id", jobs.c.run_id)
sa.Index(
    "idx_jobs_one_active_discover",
    jobs.c.job_type,
    unique=True,
    sqlite_where=sa.text("job_type = 'discover' AND state IN ('waiting', 'running')"),
)
sa.Index(
    "idx_jobs_one_active_move_per_folder",
    jobs.c.run_id,
    unique=True,
    sqlite_where=sa.text("job_type = 'move' AND state IN ('waiting', 'running')"),
)
sa.Index(
    "idx_jobs_one_running_move",
    jobs.c.job_type,
    unique=True,
    sqlite_where=sa.text("job_type = 'move' AND state = 'running'"),
)
sa.Index(
    "idx_jobs_one_active_delete_per_folder",
    jobs.c.run_id,
    unique=True,
    sqlite_where=sa.text("job_type = 'delete' AND state IN ('waiting', 'running')"),
)
sa.Index(
    "idx_jobs_one_running_delete",
    jobs.c.job_type,
    unique=True,
    sqlite_where=sa.text("job_type = 'delete' AND state = 'running'"),
)

__all__ = [
    "DELETE_REQUIRES_COMPLETED_MOVE_TRIGGER",
    "JOB_STATES",
    "JOB_TYPES",
    "jobs",
]
