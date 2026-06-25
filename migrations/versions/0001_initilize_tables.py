from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision = "0001_initilize_tables"
down_revision = None
branch_labels = None
depends_on = None

RUN_STATUSES = (
    "new",
    "copied",
    "moved",
    "missing",
)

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


def upgrade() -> None:
    op.create_table(
        "runs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("folder_name", sa.Text(), nullable=False),
        sa.Column("source_path", sa.Text(), nullable=False),
        sa.Column("folder_created_at", sa.Text(), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("first_seen_at", sa.Text(), nullable=False),
        sa.Column("last_seen_at", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.Text(), nullable=False),
        sa.CheckConstraint("size_bytes >= 0", name="ck_runs_size_bytes_nonnegative"),
        sa.CheckConstraint(
            f"status IN ({_sql_values(RUN_STATUSES)})",
            name="ck_runs_status",
        ),
        sa.UniqueConstraint("source_path", name="uq_runs_source_path"),
        sqlite_autoincrement=True,
    )
    op.create_index("idx_runs_status", "runs", ["status"])
    op.create_index("idx_runs_folder_name", "runs", ["folder_name"])

    op.create_table(
        "jobs",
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
            f"job_type IN ({_sql_values(JOB_TYPES)})",
            name="ck_jobs_job_type",
        ),
        sa.CheckConstraint(
            f"state IN ({_sql_values(JOB_STATES)})",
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
            ["runs.id"],
            name="fk_jobs_run_id_runs",
            ondelete="RESTRICT",
        ),
        sqlite_autoincrement=True,
    )
    op.create_index("idx_jobs_state", "jobs", ["state"])
    op.create_index("idx_jobs_type_state", "jobs", ["job_type", "state"])
    op.create_index("idx_jobs_run_id", "jobs", ["run_id"])
    op.create_index(
        "idx_jobs_one_active_discover",
        "jobs",
        ["job_type"],
        unique=True,
        sqlite_where=sa.text("job_type = 'discover' AND state IN ('waiting', 'running')"),
    )
    op.create_index(
        "idx_jobs_one_active_move_per_folder",
        "jobs",
        ["run_id"],
        unique=True,
        sqlite_where=sa.text("job_type = 'move' AND state IN ('waiting', 'running')"),
    )
    op.create_index(
        "idx_jobs_one_running_move",
        "jobs",
        ["job_type"],
        unique=True,
        sqlite_where=sa.text("job_type = 'move' AND state = 'running'"),
    )
    op.create_index(
        "idx_jobs_one_active_delete_per_folder",
        "jobs",
        ["run_id"],
        unique=True,
        sqlite_where=sa.text("job_type = 'delete' AND state IN ('waiting', 'running')"),
    )
    op.create_index(
        "idx_jobs_one_running_delete",
        "jobs",
        ["job_type"],
        unique=True,
        sqlite_where=sa.text("job_type = 'delete' AND state = 'running'"),
    )

    # SQLite triggers are not exposed by Alembic operation helpers.
    op.execute(
        """
        CREATE TRIGGER trg_jobs_delete_requires_completed_move
        BEFORE INSERT ON jobs
        WHEN NEW.job_type = 'delete'
        BEGIN
            SELECT CASE
                WHEN NOT EXISTS (
                    SELECT 1
                    FROM jobs
                    WHERE job_type = 'move'
                      AND state = 'complete'
                      AND run_id = NEW.run_id
                )
                THEN RAISE(ABORT, 'delete job requires a completed move job')
            END;
        END;
        """,
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_jobs_delete_requires_completed_move")
    op.drop_index("idx_jobs_one_running_delete", table_name="jobs")
    op.drop_index("idx_jobs_one_active_delete_per_folder", table_name="jobs")
    op.drop_index("idx_jobs_one_running_move", table_name="jobs")
    op.drop_index("idx_jobs_one_active_move_per_folder", table_name="jobs")
    op.drop_index("idx_jobs_one_active_discover", table_name="jobs")
    op.drop_index("idx_jobs_run_id", table_name="jobs")
    op.drop_index("idx_jobs_type_state", table_name="jobs")
    op.drop_index("idx_jobs_state", table_name="jobs")
    op.drop_table("jobs")
    op.drop_index("idx_runs_folder_name", table_name="runs")
    op.drop_index("idx_runs_status", table_name="runs")
    op.drop_table("runs")


def _sql_values(values: Sequence[str]) -> str:
    return ", ".join(f"'{value}'" for value in values)
