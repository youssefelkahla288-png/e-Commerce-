"""
extract_schema.py — writes the database structure (tables + columns) to schema.json.
Run once after building the DB:  python -m scripts.extract_schema
"""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

from app.config import settings


def _quote_identifier(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def extract_schema(
    db_path: str | Path | None = None,
    schema_path: str | Path | None = None,
) -> dict:
    """Extract the SQLite schema and write it to JSON."""
    database = Path(db_path or settings.db_path)
    destination = Path(schema_path or settings.schema_path)

    if not database.is_file():
        raise FileNotFoundError(f"SQLite database not found: {database}")

    schema = {}
    with closing(sqlite3.connect(database)) as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
        tables = [row[0] for row in cursor.fetchall()]

        for table in tables:
            quoted_table = _quote_identifier(table)
            cursor.execute(f"PRAGMA table_info({quoted_table})")
            columns = cursor.fetchall()
            table_schema = []

            for col in columns:
                col_name, col_type = col[1], col[2]
                entry = {"column": col_name, "type": col_type}

                if "CHAR" in col_type.upper() or "TEXT" in col_type.upper():
                    quoted_column = _quote_identifier(col_name)
                    cursor.execute(
                        f"SELECT DISTINCT {quoted_column} FROM {quoted_table} "
                        f"WHERE {quoted_column} IS NOT NULL LIMIT 5"
                    )
                    entry["sample_values"] = [row[0] for row in cursor.fetchall()]

                table_schema.append(entry)

            schema[table] = table_schema

    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8") as file:
        json.dump(schema, file, indent=2)

    return schema


def main():
    schema = extract_schema()
    print(f"✅ Schema written to {settings.schema_path}")
    print(json.dumps(schema, indent=2))


if __name__ == "__main__":
    main()
