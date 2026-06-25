from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import click
import structlog

from nextseq_transfer.config import (
    DEFAULT_POLLING_INTERVAL_SECONDS,
    DEFAULT_QUIET_PERIOD_SECONDS,
    DEFAULT_RETENTION_WEEKS,
    DEFAULT_SQLITE_PATH,
    ConfigError,
    Settings,
)
from nextseq_transfer.logging import configure_logging

LOGGER = structlog.get_logger(__name__)


class RuntimeConfig:
    def __init__(
        self,
        *,
        log_level: str,
        source_root: Path | None,
        destination_root: Path | None,
        polling_interval_seconds: int | None,
        quiet_period_seconds: int | None,
        sqlite_path: Path | None,
        retention_weeks: int | None,
        deletion_enabled: bool | None,
        dry_run: bool | None,
    ) -> None:
        self.log_level = log_level
        self.overrides = {
            "source_root": source_root,
            "destination_root": destination_root,
            "polling_interval_seconds": polling_interval_seconds,
            "quiet_period_seconds": quiet_period_seconds,
            "sqlite_path": sqlite_path,
            "retention_weeks": retention_weeks,
            "deletion_enabled": deletion_enabled,
            "dry_run": dry_run,
        }


@click.group(
    context_settings={"help_option_names": ["-h", "--help"]},
    invoke_without_command=True,
)
@click.option(
    "--log-level",
    type=click.Choice(["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"], case_sensitive=False),
    default="INFO",
    show_default=True,
    help="Logging threshold.",
)
@click.option(
    "--source-root",
    type=click.Path(path_type=Path),
    default=None,
    help="Illumina-populated NFS source root.",
)
@click.option(
    "--destination-root",
    type=click.Path(path_type=Path),
    default=None,
    help="User-accessible NFS destination root.",
)
@click.option(
    "--polling-interval-seconds",
    type=click.IntRange(min=1),
    default=None,
    show_default=str(DEFAULT_POLLING_INTERVAL_SECONDS),
    help="Polling interval for daemon mode.",
)
@click.option(
    "--quiet-period-seconds",
    type=click.IntRange(min=1),
    default=None,
    show_default=str(DEFAULT_QUIET_PERIOD_SECONDS),
    help="Readiness quiescence period.",
)
@click.option(
    "--sqlite-path",
    type=click.Path(path_type=Path),
    default=None,
    show_default=str(DEFAULT_SQLITE_PATH),
    help="SQLite job ledger path.",
)
@click.option(
    "--retention-weeks",
    type=click.IntRange(min=0),
    default=None,
    show_default=str(DEFAULT_RETENTION_WEEKS),
    help="Source retention window after verified transfer.",
)
@click.option(
    "--deletion-enabled/--deletion-disabled",
    default=None,
    help="Enable or disable source deletion for retention cleanup.",
)
@click.option(
    "--dry-run/--no-dry-run",
    default=None,
    help="Enable or disable dry-run mode.",
)
@click.pass_context
def app(
    ctx: click.Context,
    log_level: str,
    source_root: Path | None,
    destination_root: Path | None,
    polling_interval_seconds: int | None,
    quiet_period_seconds: int | None,
    sqlite_path: Path | None,
    retention_weeks: int | None,
    deletion_enabled: bool | None,
    dry_run: bool | None,
) -> None:
    """Transfer completed NextSeq 1000 run folders between NFS roots."""
    ctx.obj = RuntimeConfig(
        log_level=log_level.upper(),
        source_root=source_root,
        destination_root=destination_root,
        polling_interval_seconds=polling_interval_seconds,
        quiet_period_seconds=quiet_period_seconds,
        sqlite_path=sqlite_path,
        retention_weeks=retention_weeks,
        deletion_enabled=deletion_enabled,
        dry_run=dry_run,
    )

    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


@app.command()
@click.pass_context
def scan(ctx: click.Context) -> None:
    """Scan the source root for run folders."""
    _run_placeholder(ctx, "scan")


@app.command()
@click.pass_context
def daemon(ctx: click.Context) -> None:
    """Run the long-lived polling daemon."""
    _run_placeholder(ctx, "daemon")


@app.command()
@click.pass_context
def status(ctx: click.Context) -> None:
    """Show transfer service status."""
    _run_placeholder(ctx, "status")


@app.command("dry-run")
@click.pass_context
def dry_run(ctx: click.Context) -> None:
    """Evaluate what would transfer without writing data."""
    _run_placeholder(ctx, "dry-run")


def main(argv: Sequence[str] | None = None) -> int:
    try:
        app.main(
            args=list(argv) if argv is not None else None,
            prog_name="nextseq-transfer",
            standalone_mode=False,
        )
    except click.ClickException as exc:
        exc.show()
        return exc.exit_code
    except click.exceptions.Exit as exc:
        return exc.exit_code

    return 0


def entry() -> None:
    app(prog_name="nextseq-transfer")


def _run_placeholder(ctx: click.Context, command: str) -> None:
    runtime_config = ctx.find_object(RuntimeConfig)

    if runtime_config is None:
        runtime_config = RuntimeConfig(
            log_level="INFO",
            source_root=None,
            destination_root=None,
            polling_interval_seconds=None,
            quiet_period_seconds=None,
            sqlite_path=None,
            retention_weeks=None,
            deletion_enabled=None,
            dry_run=None,
        )

    configure_logging(runtime_config.log_level)

    try:
        settings = Settings.from_env_with_overrides(**runtime_config.overrides)
        settings.validate()
    except ConfigError as exc:
        raise click.UsageError(f"configuration error: {exc}") from exc

    LOGGER.info(
        "command placeholder executed",
        command=command,
        source_root=str(settings.source_root),
        destination_root=str(settings.destination_root),
        dry_run=settings.dry_run,
    )
    click.echo(f"{command} command is not implemented yet")
