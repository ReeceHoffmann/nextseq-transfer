from __future__ import annotations

import pytest
import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError

from nextseq_transfer.tables import DELETE_REQUIRES_COMPLETED_MOVE_TRIGGER, jobs

from .fake import fake_job, fake_run
from .helpers import (
    assert_columns_match_table_definition,
    reflected_checks,
    reflected_indexes,
    sqlite_where,
)


def test_jobs_schema_matches_table_definition(migrated_engine):
    assert_columns_match_table_definition(migrated_engine, jobs)

    inspector = sa.inspect(migrated_engine)
    assert inspector.get_pk_constraint("jobs")["constrained_columns"] == ["id"]
    assert inspector.get_unique_constraints("jobs") == []
    assert reflected_checks(migrated_engine, "jobs") == {
        "ck_jobs_discover_has_no_folder": "job_type != 'discover' OR run_id IS NULL",
        "ck_jobs_error_requires_error_message": ("state != 'error' OR error_message IS NOT NULL"),
        "ck_jobs_folder_required_for_folder_jobs": ("job_type = 'discover' OR run_id IS NOT NULL"),
        "ck_jobs_job_type": "job_type IN ('discover', 'move', 'delete')",
        "ck_jobs_running_requires_started_at": "state != 'running' OR started_at IS NOT NULL",
        "ck_jobs_state": "state IN ('waiting', 'running', 'complete', 'error')",
        "ck_jobs_terminal_requires_finished_at": (
            "state NOT IN ('complete', 'error') OR finished_at IS NOT NULL"
        ),
    }
    assert inspector.get_foreign_keys("jobs") == [
        {
            "name": "fk_jobs_run_id_runs",
            "constrained_columns": ["run_id"],
            "referred_schema": None,
            "referred_table": "runs",
            "referred_columns": ["id"],
            "options": {"ondelete": "RESTRICT"},
        },
    ]

    indexes = reflected_indexes(migrated_engine, "jobs")
    assert {
        name: (index["column_names"], index["unique"], sqlite_where(index))
        for name, index in indexes.items()
    } == {
        "idx_jobs_one_active_delete_per_folder": (
            ["run_id"],
            1,
            "job_type = 'delete' AND state IN ('waiting', 'running')",
        ),
        "idx_jobs_one_active_discover": (
            ["job_type"],
            1,
            "job_type = 'discover' AND state IN ('waiting', 'running')",
        ),
        "idx_jobs_one_active_move_per_folder": (
            ["run_id"],
            1,
            "job_type = 'move' AND state IN ('waiting', 'running')",
        ),
        "idx_jobs_one_running_delete": (
            ["job_type"],
            1,
            "job_type = 'delete' AND state = 'running'",
        ),
        "idx_jobs_one_running_move": (
            ["job_type"],
            1,
            "job_type = 'move' AND state = 'running'",
        ),
        "idx_jobs_run_id": (["run_id"], 0, None),
        "idx_jobs_state": (["state"], 0, None),
        "idx_jobs_type_state": (["job_type", "state"], 0, None),
    }

    with migrated_engine.connect() as connection:
        triggers = connection.execute(
            sa.text("SELECT name FROM sqlite_master WHERE type = 'trigger'"),
        ).scalars()

    assert list(triggers) == [DELETE_REQUIRES_COMPLETED_MOVE_TRIGGER]


def test_jobs_check_constraints_are_enforced(migrated_engine):
    with migrated_engine.begin() as connection:
        run = fake_run(connection, "250101_A001")

        assert fake_job(connection, "discover", "waiting").id == 1

        with pytest.raises(IntegrityError):
            fake_job(connection, "archive", "waiting")

        with pytest.raises(IntegrityError):
            fake_job(connection, "discover", "queued")

        with pytest.raises(IntegrityError):
            fake_job(connection, "move", "waiting")

        with pytest.raises(IntegrityError):
            fake_job(connection, "discover", "waiting", run=run)

        with pytest.raises(IntegrityError):
            fake_job(connection, "move", "running", run=run)

        with pytest.raises(IntegrityError):
            fake_job(connection, "move", "complete", run=run)

        with pytest.raises(IntegrityError):
            fake_job(
                connection,
                "move",
                "error",
                run=run,
                finished_at="2026-06-25T17:05:00Z",
            )


def test_jobs_active_job_uniqueness_constraints_are_enforced(migrated_engine):
    with migrated_engine.begin() as connection:
        first_run = fake_run(connection, "250101_A001")
        second_run = fake_run(connection, "250102_A001")
        third_run = fake_run(connection, "250103_A001")

        fake_job(connection, "discover", "waiting")
        with pytest.raises(IntegrityError):
            fake_job(
                connection,
                "discover",
                "running",
                started_at="2026-06-25T17:02:00Z",
            )

        fake_job(connection, "move", "waiting", run=first_run)
        with pytest.raises(IntegrityError):
            fake_job(
                connection,
                "move",
                "running",
                run=first_run,
                started_at="2026-06-25T17:02:00Z",
            )

        fake_job(
            connection,
            "move",
            "running",
            run=second_run,
            started_at="2026-06-25T17:02:00Z",
        )
        with pytest.raises(IntegrityError):
            fake_job(
                connection,
                "move",
                "running",
                run=third_run,
                started_at="2026-06-25T17:03:00Z",
            )


def test_jobs_delete_constraints_are_enforced(migrated_engine):
    with migrated_engine.begin() as connection:
        first_run = fake_run(connection, "250101_A001")
        second_run = fake_run(connection, "250102_A001")
        third_run = fake_run(connection, "250103_A001")
        fourth_run = fake_run(connection, "250104_A001")

        with pytest.raises(IntegrityError):
            fake_job(connection, "delete", "waiting", run=first_run)

        fake_job(
            connection,
            "move",
            "complete",
            run=first_run,
            started_at="2026-06-25T17:02:00Z",
            finished_at="2026-06-25T17:05:00Z",
        )
        assert fake_job(connection, "delete", "waiting", run=first_run)

        with pytest.raises(IntegrityError):
            fake_job(
                connection,
                "delete",
                "running",
                run=first_run,
                started_at="2026-06-25T17:10:00Z",
            )

        for run in (second_run, third_run, fourth_run):
            fake_job(
                connection,
                "move",
                "complete",
                run=run,
                started_at="2026-06-25T17:02:00Z",
                finished_at="2026-06-25T17:05:00Z",
            )
        fake_job(
            connection,
            "delete",
            "running",
            run=second_run,
            started_at="2026-06-25T17:10:00Z",
        )
        fake_job(connection, "delete", "waiting", run=third_run)

        with pytest.raises(IntegrityError):
            fake_job(
                connection,
                "delete",
                "running",
                run=fourth_run,
                started_at="2026-06-25T17:11:00Z",
            )
