from __future__ import annotations

import sqlalchemy as sa


def assert_columns_match_table_definition(engine: sa.Engine, table: sa.Table) -> None:
    reflected_columns = {
        column["name"]: column for column in sa.inspect(engine).get_columns(table.name)
    }

    assert list(reflected_columns) == list(table.c.keys())

    sqlite_dialect = engine.dialect
    for expected_column in table.c:
        reflected_column = reflected_columns[expected_column.name]
        assert reflected_column["type"].compile(
            dialect=sqlite_dialect
        ) == expected_column.type.compile(
            dialect=sqlite_dialect,
        )
        assert reflected_column["nullable"] is expected_column.nullable
        assert reflected_column["primary_key"] == int(expected_column.primary_key)


def reflected_checks(engine: sa.Engine, table_name: str) -> dict[str, str]:
    return {
        constraint["name"]: constraint["sqltext"]
        for constraint in sa.inspect(engine).get_check_constraints(table_name)
    }


def reflected_indexes(engine: sa.Engine, table_name: str) -> dict[str, dict[str, object]]:
    return {index["name"]: index for index in sa.inspect(engine).get_indexes(table_name)}


def sqlite_where(index: dict[str, object]) -> str | None:
    where_clause = index["dialect_options"].get("sqlite_where")  # type: ignore[union-attr]
    return None if where_clause is None else str(where_clause)
