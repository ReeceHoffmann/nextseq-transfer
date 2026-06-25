---
name: sqlite-migrations
description: Use when creating, modifying, reviewing, or debugging Alembic migrations, SQLite schema changes, database tables, indexes, constraints, triggers, or schema tests in this repository.
---

# SQLite Migrations

Use this skill for schema changes and migration-specific review in
nextseq-transfer.

## Migration Rules

Use Alembic for all SQLite schema changes after the initial schema is created.
Do not evolve the schema by editing ad hoc `CREATE TABLE IF NOT EXISTS` scripts
alone.

Do not support Alembic offline migrations or SQL script generation for this
project. If Alembic is invoked without a live database connection, fail loudly
instead of generating SQL with `--sql`.

Write migrations with Alembic operation helpers such as `op.create_table`,
`op.add_column`, `op.create_index`, and `op.drop_index`. For SQLite table
alterations beyond simple supported operations, use Alembic batch migrations
with `op.batch_alter_table`.

Keep migration files deterministic and reviewable. Each migration should describe
one coherent schema change and include downgrade behavior when practical.
