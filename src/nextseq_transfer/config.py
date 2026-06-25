from __future__ import annotations

import os
from pathlib import Path
from typing import Mapping

from pydantic import Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


DEFAULT_POLLING_INTERVAL_SECONDS = 300
DEFAULT_QUIET_PERIOD_SECONDS = 1800
DEFAULT_SQLITE_PATH = Path("/var/lib/nextseq-transfer/nextseq-transfer.sqlite3")
DEFAULT_RETENTION_WEEKS = 4

ENV_PREFIX = "NEXTSEQ_TRANSFER_"


class ConfigError(ValueError):
    """Raised when runtime configuration is invalid."""


class Settings(BaseSettings):
    """Runtime settings shared by CLI, daemon, and later transfer components."""

    model_config = SettingsConfigDict(
        env_prefix=ENV_PREFIX,
        extra="ignore",
        frozen=True,
    )

    source_root: Path
    destination_root: Path
    polling_interval_seconds: int = Field(default=DEFAULT_POLLING_INTERVAL_SECONDS, ge=1)
    quiet_period_seconds: int = Field(default=DEFAULT_QUIET_PERIOD_SECONDS, ge=1)
    sqlite_path: Path = Field(default=DEFAULT_SQLITE_PATH)
    retention_weeks: int = Field(default=DEFAULT_RETENTION_WEEKS, ge=0)
    deletion_enabled: bool = False
    dry_run: bool = False

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> "Settings":
        return cls.from_env_with_overrides(environ)

    @classmethod
    def from_env_with_overrides(
        cls,
        environ: Mapping[str, str] | None = None,
        **overrides: object,
    ) -> "Settings":
        data = _settings_data_from_env(os.environ if environ is None else environ)
        data.update({key: value for key, value in overrides.items() if value is not None})

        try:
            return cls.model_validate(data)
        except ValidationError as exc:
            raise ConfigError(_format_validation_error(exc)) from exc

    def validate(self) -> None:
        _validate_runtime_directory(self.source_root, "source root")
        _validate_runtime_directory(self.destination_root, "destination root")

        if self.source_root.resolve() == self.destination_root.resolve():
            raise ConfigError("source root and destination root must be different paths")

        if self.source_root.resolve() in self.destination_root.resolve().parents:
            raise ConfigError("destination root must not be inside source root")

        if self.destination_root.resolve() in self.source_root.resolve().parents:
            raise ConfigError("source root must not be inside destination root")

        if self.sqlite_path == Path("/"):
            raise ConfigError("SQLite path must not be the filesystem root")

        if not self.sqlite_path.is_absolute():
            raise ConfigError("SQLite path must be absolute")

        if self.sqlite_path.exists() and self.sqlite_path.is_dir():
            raise ConfigError("SQLite path must be a file path, not a directory")

    def with_overrides(self, **overrides: object) -> "Settings":
        data = self.model_dump()
        data.update({key: value for key, value in overrides.items() if value is not None})

        try:
            return Settings.model_validate(data)
        except ValidationError as exc:
            raise ConfigError(_format_validation_error(exc)) from exc


def _settings_data_from_env(env: Mapping[str, str]) -> dict[str, object]:
    data = {}

    for field_name, field_info in Settings.model_fields.items():
        env_name = f"{ENV_PREFIX}{field_name.upper()}"
        value = env.get(env_name)

        if value is None:
            continue

        if field_info.annotation is bool:
            data[field_name] = _parse_boolean_env_value(env_name, value)
        elif value != "":
            data[field_name] = value

    return data


def _parse_boolean_env_value(env_name: str, value: str) -> bool:
    if value == "true":
        return True

    if value == "false":
        return False

    raise ConfigError(f"{env_name}: Input should be 'true' or 'false'")


def _format_validation_error(error: ValidationError) -> str:
    messages = []

    for issue in error.errors():
        field_name = issue["loc"][0]
        env_name = f"{ENV_PREFIX}{str(field_name).upper()}"
        messages.append(f"{env_name}: {issue['msg']}")

    return "; ".join(messages)


def _validate_runtime_directory(path: Path, label: str) -> None:
    if not path.is_absolute():
        raise ConfigError(f"{label} must be an absolute path")

    if path == Path("/"):
        raise ConfigError(f"{label} must not be the filesystem root")

    if not path.exists():
        raise ConfigError(f"{label} does not exist: {path}")

    if not path.is_dir():
        raise ConfigError(f"{label} must be a directory: {path}")
