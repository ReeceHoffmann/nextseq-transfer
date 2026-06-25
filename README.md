# NextSeq Transfer

Dockerized Python service scaffold for moving completed NextSeq 1000 run folders from the Illumina-populated NFS source root to the user-accessible NFS destination root.

This initial scaffold provides configuration, CLI placeholders, structured logging, Docker runtime files, and smoke tests. It does not implement transfer, deletion, daemon polling, SQLite job state, or run readiness behavior yet.

## Local Development

Install the package and development tools:

```sh
uv sync --group dev
```

Run tests:

```sh
uv run --group dev pytest
```

With `mise`, the same test command is available as:

```sh
mise run test
```

Run the CLI:

```sh
nextseq-transfer --help
nextseq-transfer scan
nextseq-transfer daemon
nextseq-transfer status
nextseq-transfer dry-run
```

Top-level CLI help does not require live NFS mounts. Runtime subcommands validate configured paths before executing.

## Configuration

Configuration is read from environment variables.
Boolean values must be `true` or `false` when specified.
Path values must be valid from the service process's runtime environment. In Docker, that means the in-container mount paths created by the volume mappings.

| Variable | Default | Description |
| --- | --- | --- |
| `NEXTSEQ_TRANSFER_SOURCE_ROOT` | Required | Illumina-populated NFS source root. |
| `NEXTSEQ_TRANSFER_DESTINATION_ROOT` | Required | User-accessible NFS destination root. |
| `NEXTSEQ_TRANSFER_POLLING_INTERVAL_SECONDS` | `300` | Polling interval for the daemon. |
| `NEXTSEQ_TRANSFER_QUIET_PERIOD_SECONDS` | `1800` | Quiescence period used by readiness logic in later work. |
| `NEXTSEQ_TRANSFER_SQLITE_PATH` | `/var/lib/nextseq-transfer/nextseq-transfer.sqlite3` | SQLite job ledger path for later work. |
| `NEXTSEQ_TRANSFER_RETENTION_WEEKS` | `4` | Source retention window after verified transfer. |
| `NEXTSEQ_TRANSFER_DELETION_ENABLED` | `false` | Enables source deletion when retention cleanup is implemented. Disabled by default. |
| `NEXTSEQ_TRANSFER_DRY_RUN` | `false` | Enables dry-run mode for commands that support it. |

## Docker

Build the image:

```sh
docker build -t nextseq-transfer .
```

Example runtime command:

```sh
docker run --rm \
  -e NEXTSEQ_TRANSFER_SOURCE_ROOT=/data/source \
  -e NEXTSEQ_TRANSFER_DESTINATION_ROOT=/data/destination \
  -v "$HOST_SOURCE_ROOT:/data/source:ro" \
  -v "$HOST_DESTINATION_ROOT:/data/destination" \
  nextseq-transfer --help
```

The container entrypoint is `nextseq-transfer` and does not assume systemd inside the container.
