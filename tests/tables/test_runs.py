from __future__ import annotations

import pytest
import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError

from nextseq_transfer.tables import runs

from .fake import fake_run
from .helpers import (
    assert_columns_match_table_definition,
    reflected_checks,
    reflected_indexes,
)


def test_runs_schema_matches_table_definition(migrated_engine):
    assert_columns_match_table_definition(migrated_engine, runs)

    inspector = sa.inspect(migrated_engine)
    assert inspector.get_pk_constraint("runs")["constrained_columns"] == ["id"]
    assert inspector.get_unique_constraints("runs") == [
        {"name": "uq_runs_source_path", "column_names": ["source_path"]},
    ]
    assert reflected_checks(migrated_engine, "runs") == {
        "ck_runs_size_bytes_nonnegative": "size_bytes >= 0",
        "ck_runs_status": "status IN ('new', 'copied', 'moved', 'missing')",
    }

    indexes = reflected_indexes(migrated_engine, "runs")
    assert indexes["idx_runs_status"]["column_names"] == ["status"]
    assert indexes["idx_runs_status"]["unique"] == 0
    assert indexes["idx_runs_folder_name"]["column_names"] == ["folder_name"]
    assert indexes["idx_runs_folder_name"]["unique"] == 0


def test_runs_constraints_are_enforced(migrated_engine):
    with migrated_engine.begin() as connection:
        first_run = fake_run(connection, "250101_A001")
        second_run = fake_run(connection, "250102_A001")

        # Valid statuses pass; unsupported statuses fail ck_runs_status.
        fake_run(connection, "250103_A001", status="copied")
        with pytest.raises(IntegrityError):
            fake_run(connection, "250104_A001", status="unknown")

        # Zero is a valid size; negative sizes fail ck_runs_size_bytes_nonnegative.
        fake_run(connection, "250105_A001", size_bytes=0)
        with pytest.raises(IntegrityError):
            fake_run(connection, "250106_A001", size_bytes=-1)

        # Folder names may repeat, but source paths fail uq_runs_source_path.
        fake_run(connection, "250101_A001", source_path="/source/250101_A001-copy")
        with pytest.raises(IntegrityError):
            fake_run(connection, "250107_A001", source_path=first_run.source_path)

    assert first_run.id == 1
    assert second_run.id == 2
