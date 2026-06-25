# Project Agent Instructions

## Database Access

Use SQLAlchemy Core for database schema definitions and query construction.
Prefer `Table`, `Column`, `MetaData`, `select`, `insert`, `update`, `delete`,
and SQLAlchemy expression objects over raw SQL strings.

Do not use SQLAlchemy ORM features in this project. Avoid declarative models,
mapped classes, ORM `Session`, relationship loaders, and ORM query APIs unless
the project direction is explicitly changed.

Run database writes, multi-statement reads, and read-modify-write flows inside
explicit SQLAlchemy Core transactions, such as `engine.begin()` or
`connection.begin()`. Do not avoid transactions because ORM `Session` is
disallowed.

Raw SQL should be rare. Use it only when SQLAlchemy Core or Alembic cannot
express the needed SQLite-specific operation clearly, and keep it isolated with
a short explanation of why it is necessary.

For SQLite schema changes or Alembic migration work, use the repo skill
`sqlite-migrations`.
