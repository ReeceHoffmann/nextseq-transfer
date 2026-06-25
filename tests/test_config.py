from pathlib import Path

import pytest

from nextseq_transfer.config import (
    ConfigError,
    Settings,
)


def test_settings_requires_source_and_destination_roots():
    with pytest.raises(
        ConfigError,
        match="NEXTSEQ_TRANSFER_SOURCE_ROOT: Field required",
    ):
        Settings.from_env({})


def test_settings_defaults_optional_values(tmp_path):
    source_root = tmp_path / "source"
    destination_root = tmp_path / "destination"

    settings = Settings.from_env(
        {
            "NEXTSEQ_TRANSFER_SOURCE_ROOT": str(source_root),
            "NEXTSEQ_TRANSFER_DESTINATION_ROOT": str(destination_root),
        },
    )

    assert settings.source_root == source_root
    assert settings.destination_root == destination_root
    assert settings.polling_interval_seconds == 300
    assert settings.quiet_period_seconds == 1800
    assert settings.retention_weeks == 4
    assert settings.deletion_enabled is False
    assert settings.dry_run is False


def test_settings_reads_env_overrides(tmp_path):
    source_root = tmp_path / "source"
    destination_root = tmp_path / "destination"
    sqlite_path = tmp_path / "state.sqlite3"

    settings = Settings.from_env(
        {
            "NEXTSEQ_TRANSFER_SOURCE_ROOT": str(source_root),
            "NEXTSEQ_TRANSFER_DESTINATION_ROOT": str(destination_root),
            "NEXTSEQ_TRANSFER_POLLING_INTERVAL_SECONDS": "10",
            "NEXTSEQ_TRANSFER_QUIET_PERIOD_SECONDS": "20",
            "NEXTSEQ_TRANSFER_SQLITE_PATH": str(sqlite_path),
            "NEXTSEQ_TRANSFER_RETENTION_WEEKS": "8",
            "NEXTSEQ_TRANSFER_DELETION_ENABLED": "true",
            "NEXTSEQ_TRANSFER_DRY_RUN": "true",
        },
    )

    assert settings.source_root == source_root
    assert settings.destination_root == destination_root
    assert settings.polling_interval_seconds == 10
    assert settings.quiet_period_seconds == 20
    assert settings.sqlite_path == sqlite_path
    assert settings.retention_weeks == 8
    assert settings.deletion_enabled is True
    assert settings.dry_run is True


def test_validate_accepts_safe_existing_paths(tmp_path):
    source_root = tmp_path / "source"
    destination_root = tmp_path / "destination"
    source_root.mkdir()
    destination_root.mkdir()

    Settings(
        source_root=source_root,
        destination_root=destination_root,
        sqlite_path=tmp_path / "state.sqlite3",
    ).validate()


def test_validate_rejects_missing_source_path(tmp_path):
    destination_root = tmp_path / "destination"
    destination_root.mkdir()

    with pytest.raises(ConfigError, match="source root does not exist"):
        Settings(
            source_root=tmp_path / "missing",
            destination_root=destination_root,
            sqlite_path=tmp_path / "state.sqlite3",
        ).validate()


def test_validate_rejects_unsafe_root_path(tmp_path):
    destination_root = tmp_path / "destination"
    destination_root.mkdir()

    with pytest.raises(ConfigError, match="source root must not be the filesystem root"):
        Settings(
            source_root=Path("/"),
            destination_root=destination_root,
            sqlite_path=tmp_path / "state.sqlite3",
        ).validate()


def test_validate_rejects_destination_inside_source(tmp_path):
    source_root = tmp_path / "source"
    destination_root = source_root / "destination"
    destination_root.mkdir(parents=True)

    with pytest.raises(ConfigError, match="destination root must not be inside source root"):
        Settings(
            source_root=source_root,
            destination_root=destination_root,
            sqlite_path=tmp_path / "state.sqlite3",
        ).validate()


@pytest.mark.parametrize(
    ("env_value", "expected"),
    [
        ("true", True),
        ("false", False),
    ],
)
def test_boolean_env_values(env_value, expected):
    settings = Settings.from_env(
        {
            "NEXTSEQ_TRANSFER_SOURCE_ROOT": "/source",
            "NEXTSEQ_TRANSFER_DESTINATION_ROOT": "/destination",
            "NEXTSEQ_TRANSFER_DELETION_ENABLED": env_value,
        },
    )

    assert settings.deletion_enabled is expected


@pytest.mark.parametrize("env_value", ["", "1", "yes", "on", "0", "no", "off", "TRUE"])
def test_invalid_boolean_env_value_fails(env_value):
    with pytest.raises(ConfigError, match="NEXTSEQ_TRANSFER_DELETION_ENABLED"):
        Settings.from_env({"NEXTSEQ_TRANSFER_DELETION_ENABLED": env_value})
