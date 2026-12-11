import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from scripts import setup_project


class SetupProjectTests(unittest.TestCase):
    def test_initializes_database_and_schema_without_api_key(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            db_path = temp_path / "catalog.sqlite3"
            schema_path = temp_path / "schema.json"

            with patch.object(
                setup_project,
                "settings",
                SimpleNamespace(
                    openai_api_key="",
                    db_path=str(db_path),
                    schema_path=str(schema_path),
                    vectorstore_dir=str(temp_path / "vectorstore"),
                ),
            ):
                result = setup_project.setup_project(
                    db_path=db_path,
                    schema_path=schema_path,
                    build_vectorstore_requested=True,
                )

            self.assertEqual(result["database_status"], "initialized")
            self.assertEqual(result["table_count"], 3)
            self.assertEqual(result["vectorstore_status"], "skipped-no-api-key")
            self.assertTrue(db_path.is_file())
            self.assertTrue(schema_path.is_file())

    def test_preserves_existing_database_rows(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            db_path = temp_path / "catalog.sqlite3"
            schema_path = temp_path / "schema.json"

            setup_project.setup_project(db_path=db_path, schema_path=schema_path)
            with closing(sqlite3.connect(db_path)) as connection, connection:
                connection.execute("INSERT INTO categories (name) VALUES (?)", ("Test",))

            result = setup_project.setup_project(db_path=db_path, schema_path=schema_path)

            with closing(sqlite3.connect(db_path)) as connection:
                row = connection.execute(
                    "SELECT name FROM categories WHERE name = ?", ("Test",)
                ).fetchone()
            self.assertEqual(row[0], "Test")
            self.assertEqual(result["database_status"], "initialized")

    def test_demo_database_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            db_path = temp_path / "demo.sqlite3"
            schema_path = temp_path / "schema.json"

            first = setup_project.setup_project(
                db_path=db_path,
                schema_path=schema_path,
                demo=True,
            )
            original_bytes = db_path.read_bytes()

            second = setup_project.setup_project(
                db_path=db_path,
                schema_path=schema_path,
                demo=True,
            )

            self.assertEqual(first["database_status"], "created")
            self.assertEqual(second["database_status"], "preserved-existing")
            self.assertEqual(db_path.read_bytes(), original_bytes)

    def test_demo_uses_environment_database_before_default_demo_path(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            environment_db = temp_path / "environment-demo.sqlite3"
            schema_path = temp_path / "schema.json"

            with patch.dict(
                os.environ,
                {"ECOMMERCE_DB_PATH": str(environment_db)},
                clear=False,
            ):
                first = setup_project.setup_project(
                    demo=True,
                    schema_path=schema_path,
                )
                original_bytes = environment_db.read_bytes()
                second = setup_project.setup_project(
                    demo=True,
                    schema_path=schema_path,
                )

            self.assertEqual(first["database"], str(environment_db))
            self.assertEqual(first["database_status"], "created")
            self.assertEqual(second["database_status"], "preserved-existing")
            self.assertEqual(environment_db.read_bytes(), original_bytes)

    def test_explicit_database_path_has_priority_over_environment(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            explicit_db = temp_path / "explicit.sqlite3"
            environment_db = temp_path / "environment.sqlite3"

            with patch.dict(
                os.environ,
                {"ECOMMERCE_DB_PATH": str(environment_db)},
                clear=False,
            ):
                setup_project.setup_project(
                    db_path=explicit_db,
                    schema_path=temp_path / "schema.json",
                    demo=True,
                )

            self.assertTrue(explicit_db.is_file())
            self.assertFalse(environment_db.exists())

    def test_build_vectorstore_requires_explicit_request_and_api_key(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            db_path = temp_path / "catalog.sqlite3"
            schema_path = temp_path / "schema.json"
            vectorstore_dir = temp_path / "vectorstore"

            with patch.object(
                setup_project,
                "settings",
                SimpleNamespace(
                    openai_api_key="test-key",
                    db_path=str(db_path),
                    schema_path=str(schema_path),
                    vectorstore_dir=str(vectorstore_dir),
                ),
            ), patch.object(setup_project, "build_vectorstore") as build:
                implicit = setup_project.setup_project(
                    db_path=db_path,
                    schema_path=schema_path,
                )
                explicit = setup_project.setup_project(
                    db_path=db_path,
                    schema_path=schema_path,
                    build_vectorstore_requested=True,
                )

            self.assertEqual(implicit["vectorstore_status"], "skipped")
            self.assertEqual(explicit["vectorstore_status"], "built")
            build.assert_called_once_with()

    def test_existing_vectorstore_is_preserved_unless_forced(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            db_path = temp_path / "catalog.sqlite3"
            schema_path = temp_path / "schema.json"
            vectorstore_dir = temp_path / "vectorstore"
            vectorstore_dir.mkdir()

            with patch.object(
                setup_project,
                "settings",
                SimpleNamespace(
                    openai_api_key="test-key",
                    db_path=str(db_path),
                    schema_path=str(schema_path),
                    vectorstore_dir=str(vectorstore_dir),
                ),
            ), patch.object(setup_project, "build_vectorstore") as build:
                preserved = setup_project.setup_project(
                    db_path=db_path,
                    schema_path=schema_path,
                    build_vectorstore_requested=True,
                )
                forced = setup_project.setup_project(
                    db_path=db_path,
                    schema_path=schema_path,
                    build_vectorstore_requested=True,
                    force_vectorstore=True,
                )

            self.assertEqual(preserved["vectorstore_status"], "preserved-existing")
            self.assertEqual(forced["vectorstore_status"], "built")
            build.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
