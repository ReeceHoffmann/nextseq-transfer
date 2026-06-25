from __future__ import annotations

import sqlalchemy as sa

from .metadata import metadata


RUN_STATUSES = (
    "new",
    "copied",
    "moved",
    "missing",
)


runs = sa.Table(
    "runs",
    metadata,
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
        "status IN ('new', 'copied', 'moved', 'missing')",
        name="ck_runs_status",
    ),
    sa.UniqueConstraint("source_path", name="uq_runs_source_path"),
    sqlite_autoincrement=True,
)

sa.Index("idx_runs_status", runs.c.status)
sa.Index("idx_runs_folder_name", runs.c.folder_name)

__all__ = [
    "RUN_STATUSES",
    "runs",
]
