from __future__ import annotations

from collections.abc import Iterator

import pytest
import sqlalchemy as sa

from nextseq_transfer.storage import initialize_database


@pytest.fixture
def migrated_engine(tmp_path) -> Iterator[sa.Engine]:
    sqlite_path = tmp_path / "state.sqlite3"
    initialize_database(sqlite_path)

    engine = sa.create_engine(f"sqlite:///{sqlite_path}")
    try:
        yield engine
    finally:
        engine.dispose()
