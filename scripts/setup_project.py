"""Initialize the local project assets after a fresh Git clone."""

import argparse
import os
from pathlib import Path

from app.config import BASE_DIR, settings
from scripts.build_vectorstore import build_vectorstore
from scripts.create_database import create_database
from scripts.create_demo_catalog import create_demo_catalog
from scripts.extract_schema import extract_schema

DEMO_DB_PATH = BASE_DIR / "data" / "demo_ecommerce.db"


def setup_project(
    *,
    db_path: str | Path | None = None,
    schema_path: str | Path | None = None,
    demo: bool = False,
    build_vectorstore_requested: bool = False,
    force_vectorstore: bool = False,
) -> dict:
    """Initialize SQLite and schema, with optional OpenAI vectorstore build."""
    if demo:
        environment_db = os.getenv("ECOMMERCE_DB_PATH")
        selected_db = Path(db_path or environment_db or DEMO_DB_PATH)
        try:
            create_demo_catalog(selected_db)
            database_status = "created"
        except FileExistsError:
            database_status = "preserved-existing"
    else:
        selected_db = Path(db_path or settings.db_path)
        create_database(selected_db)
        database_status = "initialized"

    selected_schema = Path(schema_path or settings.schema_path)
    schema = extract_schema(selected_db, selected_schema)

    vectorstore_status = "skipped"
    if build_vectorstore_requested:
        if not settings.openai_api_key:
            vectorstore_status = "skipped-no-api-key"
        else:
            vectorstore_dir = Path(settings.vectorstore_dir)
            if vectorstore_dir.is_dir() and not force_vectorstore:
                vectorstore_status = "preserved-existing"
            else:
                build_vectorstore()
                vectorstore_status = "built"

    return {
        "database": str(selected_db),
        "database_status": database_status,
        "schema": str(selected_schema),
        "table_count": len(schema),
        "vectorstore_status": vectorstore_status,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Initialize local SQLite and schema assets."
    )
    parser.add_argument("--demo", action="store_true", help="use the fictional demo catalog")
    parser.add_argument(
        "--build-vectorstore",
        action="store_true",
        help="build the FAQ vectorstore when an OpenAI API key is available",
    )
    parser.add_argument(
        "--force-vectorstore",
        action="store_true",
        help="replace an existing vectorstore when building",
    )
    args = parser.parse_args()

    result = setup_project(
        demo=args.demo,
        build_vectorstore_requested=args.build_vectorstore,
        force_vectorstore=args.force_vectorstore,
    )
    print(f"SQLite database: {result['database']} ({result['database_status']})")
    print(f"Schema: {result['schema']} ({result['table_count']} tables)")
    print(f"Vectorstore: {result['vectorstore_status']}")


if __name__ == "__main__":
    main()
