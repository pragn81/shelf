import dataclasses
import json
import os
from pathlib import Path
from datetime import datetime
from unittest import mock

from shelf.models import SCHEMA_VERSION, Book
from shelf.store import (
    MIGRATIONS,
    BookNotFound,
    ShelfError,
    Store,
    UnsupportedVersion,
    default_path,
)
from tests.support import ShelfTestCase

V1_FIXTURE = Path(__file__).parent / "fixtures" / "shelf_v1.json"

# The stored fields of a book, per file version. Add an entry when you bump
# SCHEMA_VERSION; never edit an old entry.
_V1_FIELDS = {"id", "title", "author", "status", "added_at", "finished_at"}
FIELDS_BY_VERSION = {
    1: _V1_FIELDS,
    2: _V1_FIELDS,
    3: _V1_FIELDS | {"tags"},
}


class StoreTest(ShelfTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.store = Store(self.shelf_path)

    def test_a_missing_file_is_an_empty_shelf(self):
        self.assertEqual(self.store.load(), [])

    def test_add_assigns_increasing_ids_and_persists(self):
        self.store.add("Dune", "Frank Herbert")
        self.store.add("Kindred", "Octavia E. Butler", "reading")

        books = Store(self.shelf_path).load()

        self.assertEqual([(b.id, b.title, b.status) for b in books], [
            (1, "Dune", "to-read"),
            (2, "Kindred", "reading"),
        ])

    def test_the_file_stores_exactly_the_fields_of_its_version(self):
        self.store.add("Dune", "Frank Herbert")

        data = json.loads(self.shelf_path.read_text(encoding="utf-8"))

        self.assertEqual(data["version"], SCHEMA_VERSION)
        self.assertEqual(set(data["books"][0]), FIELDS_BY_VERSION[SCHEMA_VERSION])

    def test_book_fields_match_the_table_for_the_current_version(self):
        # Adding or removing a field of Book means a new file format: bump
        # SCHEMA_VERSION, add a FIELDS_BY_VERSION entry and a MIGRATIONS step.
        self.assertEqual(
            {f.name for f in dataclasses.fields(Book)}, FIELDS_BY_VERSION[SCHEMA_VERSION]
        )

    def test_every_version_has_fields_and_a_migration_to_the_next(self):
        self.assertEqual(set(FIELDS_BY_VERSION), set(range(1, SCHEMA_VERSION + 1)))
        self.assertEqual(set(MIGRATIONS), set(range(1, SCHEMA_VERSION)))

    def test_a_v2_file_loads_with_empty_tags_and_is_saved_as_v3(self):
        v2_book = {
            "id": 1,
            "title": "Dune",
            "author": "Frank Herbert",
            "status": "to-read",
            "added_at": "2026-01-01T00:00:00+00:00",
            "finished_at": None,
        }
        self.assertEqual(set(v2_book), FIELDS_BY_VERSION[2])
        self.shelf_path.write_text(
            json.dumps({"version": 2, "books": [v2_book]}), encoding="utf-8"
        )

        books = self.store.load()
        self.assertEqual(books[0].tags, [])

        self.store.add("Kindred", "Octavia E. Butler", tags=["sci-fi"])
        data = json.loads(self.shelf_path.read_text(encoding="utf-8"))
        self.assertEqual(data["version"], 3)
        self.assertEqual([b["tags"] for b in data["books"]], [[], ["sci-fi"]])
        for record in data["books"]:
            self.assertEqual(set(record), FIELDS_BY_VERSION[3])

    def test_the_2_to_3_migration_adds_empty_tags_without_touching_the_input(self):
        record = {name: None for name in FIELDS_BY_VERSION[2]}

        migrated = MIGRATIONS[2]([record])

        self.assertEqual(migrated, [{**record, "tags": []}])
        self.assertNotIn("tags", record)
        self.assertEqual(set(migrated[0]), FIELDS_BY_VERSION[3])

    def test_a_v1_file_loads_with_empty_tags(self):
        self.shelf_path.write_text(V1_FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")

        books = self.store.load()

        self.assertTrue(books)
        self.assertTrue(all(book.tags == [] for book in books))

    def test_a_v1_file_has_the_v1_fields(self):
        records = json.loads(V1_FIXTURE.read_text(encoding="utf-8"))
        for record in records:
            self.assertEqual(set(record), FIELDS_BY_VERSION[1])

    def test_an_unknown_version_is_refused_and_the_file_is_untouched(self):
        content = json.dumps({"version": 99, "books": []}, indent=2) + "\n"
        self.shelf_path.write_text(content, encoding="utf-8")

        with self.assertRaisesRegex(UnsupportedVersion, "^unsupported shelf file version 99$"):
            self.store.load()

        self.assertEqual(self.shelf_path.read_text(encoding="utf-8"), content)

    def _assert_refused(self, content: str, error, message: str) -> None:
        self.shelf_path.write_text(content, encoding="utf-8")

        with self.assertRaisesRegex(error, f"^{message}$"):
            self.store.load()

        self.assertEqual(self.shelf_path.read_text(encoding="utf-8"), content)

    def test_a_missing_or_non_integer_version_is_unsupported(self):
        cases = {
            "no version": ('{"books": []}', "None"),
            "null": ('{"version": null, "books": []}', "None"),
            "string": ('{"version": "2", "books": []}', "2"),
            "float": ('{"version": 2.0, "books": []}', "2.0"),
            "boolean": ('{"version": true, "books": []}', "True"),
            "zero": ('{"version": 0, "books": []}', "0"),
            "negative": ('{"version": -1, "books": []}', "-1"),
        }
        for name, (content, shown) in cases.items():
            with self.subTest(name):
                self._assert_refused(
                    content, UnsupportedVersion, f"unsupported shelf file version {shown}"
                )

    def test_version_1_is_only_the_bare_list(self):
        self._assert_refused(
            '{"version": 1, "books": []}',
            UnsupportedVersion,
            "unsupported shelf file version 1",
        )

    def test_a_versioned_file_without_a_books_list_is_invalid(self):
        for name, content in {
            "no books": '{"version": 2}',
            "books is null": '{"version": 2, "books": null}',
            "books is an object": '{"version": 2, "books": {}}',
            "books is a string": '{"version": 2, "books": "Dune"}',
        }.items():
            with self.subTest(name):
                self._assert_refused(content, ShelfError, "invalid shelf file")

    def test_a_file_that_is_neither_a_list_nor_an_object_is_invalid(self):
        for name, content in {
            "number": "42",
            "string": '"Dune"',
            "null": "null",
            "boolean": "true",
        }.items():
            with self.subTest(name):
                self._assert_refused(content, ShelfError, "invalid shelf file")

    def test_an_invalid_file_exits_1_without_a_traceback(self):
        self.shelf_path.write_text('{"version": 2}', encoding="utf-8")

        result = self.shelf("list")

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stderr, "shelf: error: invalid shelf file\n")

    def test_every_command_refuses_an_unknown_version_with_exit_1(self):
        content = json.dumps({"version": 99, "books": []}) + "\n"
        self.shelf_path.write_text(content, encoding="utf-8")

        result = self.shelf("list")

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stderr, "shelf: error: unsupported shelf file version 99\n")
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(self.shelf_path.read_text(encoding="utf-8"), content)

    def test_finishing_a_book_records_when(self):
        book = self.store.add("Dune", "Frank Herbert")
        self.assertIsNone(book.finished_at)

        finished = self.store.move(book.id, "done")

        self.assertEqual(finished.status, "done")
        datetime.fromisoformat(finished.finished_at)  # raises if not a timestamp

    def test_moving_an_unknown_book_fails(self):
        with self.assertRaises(BookNotFound):
            self.store.move(42, "reading")

    def test_path_comes_from_shelf_path_or_defaults_to_home(self):
        with mock.patch.dict(os.environ, {"SHELF_PATH": str(self.shelf_path)}):
            self.assertEqual(default_path(), self.shelf_path)
        with mock.patch.dict(os.environ, {"HOME": str(self.home), "USERPROFILE": str(self.home)}):
            os.environ.pop("SHELF_PATH", None)
            self.assertEqual(default_path(), self.home / ".shelf.json")


class VersionOneFileTest(ShelfTestCase):
    """A file written by the unversioned program (a bare JSON list)."""

    def setUp(self) -> None:
        super().setUp()
        self.v1_bytes = V1_FIXTURE.read_bytes()
        self.shelf_path.write_bytes(self.v1_bytes)
        self.store = Store(self.shelf_path)

    def test_loading_a_v1_file_does_not_rewrite_it(self):
        books = self.store.load()

        self.assertEqual([book.id for book in books], [1, 2, 3])
        self.assertEqual(self.shelf_path.read_bytes(), self.v1_bytes)

    def test_the_first_save_after_loading_v1_writes_the_current_version(self):
        books = self.store.load()

        self.store.save(books)

        data = json.loads(self.shelf_path.read_text(encoding="utf-8"))
        self.assertIsInstance(data, dict)
        self.assertEqual(set(data), {"version", "books"})
        self.assertEqual(data["version"], SCHEMA_VERSION)
        self.assertEqual(
            data["books"], [{**record, "tags": []} for record in json.loads(self.v1_bytes)]
        )
