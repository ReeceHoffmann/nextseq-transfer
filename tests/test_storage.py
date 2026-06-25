import sqlite3

from nextseq_transfer.storage import initialize_database


def test_initialize_database_runs_migrations(tmp_path):
    sqlite_path = tmp_path / "state.sqlite3"

    initialize_database(sqlite_path)

    with sqlite3.connect(sqlite_path) as connection:
        alembic_version = connection.execute(
            "SELECT version_num FROM alembic_version",
        ).fetchone()

    assert alembic_version == ("0001_initilize_tables",)


def test_initialize_database_is_idempotent(tmp_path):
    sqlite_path = tmp_path / "state.sqlite3"

    initialize_database(sqlite_path)
    initialize_database(sqlite_path)

    with sqlite3.connect(sqlite_path) as connection:
        schema_revision = connection.execute(
            "SELECT version_num FROM alembic_version",
        ).fetchall()

    assert schema_revision == [("0001_initilize_tables",)]
