from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config


MIGRATIONS_DIR = Path.cwd() / "migrations"


def initialize_database(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    command.upgrade(_alembic_config(path), "head")


def _alembic_config(path: Path) -> Config:
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS_DIR))
    config.set_main_option("sqlalchemy.url", f"sqlite:///{path}")
    return config
