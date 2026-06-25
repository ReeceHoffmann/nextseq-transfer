import pytest
from click.testing import CliRunner

from nextseq_transfer.cli import app

runner = CliRunner()


def test_cli_help_does_not_validate_runtime_configuration(monkeypatch):
    monkeypatch.setenv("NEXTSEQ_TRANSFER_SOURCE_ROOT", "/")
    monkeypatch.delenv("NEXTSEQ_TRANSFER_DESTINATION_ROOT", raising=False)

    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "configuration error:" not in result.output
    assert "scan" in result.stdout
    assert "--source-root" in result.stdout
    source_root_help = next(line for line in result.stdout.splitlines() if "--source-root" in line)
    destination_root_help = next(
        line for line in result.stdout.splitlines() if "--destination-root" in line
    )
    assert "default" not in source_root_help.lower()
    assert "default" not in destination_root_help.lower()


def test_cli_subcommand_reports_config_error_for_missing_required_paths(monkeypatch):
    monkeypatch.delenv("NEXTSEQ_TRANSFER_SOURCE_ROOT", raising=False)
    monkeypatch.delenv("NEXTSEQ_TRANSFER_DESTINATION_ROOT", raising=False)

    result = runner.invoke(app, ["scan"])

    assert result.exit_code == 2
    assert "configuration error:" in result.output
    assert "NEXTSEQ_TRANSFER_SOURCE_ROOT" in result.output


@pytest.mark.parametrize("command", ["scan", "daemon", "status", "dry-run"])
def test_cli_placeholder_subcommands_start_with_valid_paths(command, tmp_path, monkeypatch):
    source_root = tmp_path / "source"
    destination_root = tmp_path / "destination"
    source_root.mkdir()
    destination_root.mkdir()

    monkeypatch.setenv("NEXTSEQ_TRANSFER_SOURCE_ROOT", str(source_root))
    monkeypatch.setenv("NEXTSEQ_TRANSFER_DESTINATION_ROOT", str(destination_root))
    monkeypatch.setenv("NEXTSEQ_TRANSFER_SQLITE_PATH", str(tmp_path / "state.sqlite3"))

    result = runner.invoke(app, [command])

    assert result.exit_code == 0
    assert f"{command} command is not implemented yet" in result.stdout


def test_cli_options_override_environment_values(tmp_path, monkeypatch):
    cli_source_root = tmp_path / "cli-source"
    cli_destination_root = tmp_path / "cli-destination"

    for path in [cli_source_root, cli_destination_root]:
        path.mkdir()

    monkeypatch.setenv("NEXTSEQ_TRANSFER_SOURCE_ROOT", str(tmp_path / "missing-env-source"))
    monkeypatch.setenv("NEXTSEQ_TRANSFER_DESTINATION_ROOT", str(tmp_path / "missing-env-destination"))
    monkeypatch.setenv("NEXTSEQ_TRANSFER_SQLITE_PATH", str(tmp_path / "state.sqlite3"))

    result = runner.invoke(
        app,
        [
            "--source-root",
            str(cli_source_root),
            "--destination-root",
            str(cli_destination_root),
            "scan",
        ],
    )

    assert result.exit_code == 0
    assert "scan command is not implemented yet" in result.stdout
