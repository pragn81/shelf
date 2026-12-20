"""Reading and writing the shelf file.

The shelf is one JSON file: ``~/.shelf.json``, or the file named by the
``SHELF_PATH`` environment variable. Since version 2 the file is a JSON object,
``{"version": 3, "books": [...]}``, with one object per book in ``books`` (see
``Book.to_dict``). Version 1 files are a bare JSON list; they still load, and
the first save after loading one writes the current version.

To add a version: bump ``SCHEMA_VERSION`` and add a ``MIGRATIONS`` entry that
turns the previous version's records into the new version's records.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from pathlib import Path

from shelf.models import SCHEMA_VERSION, Book, normalize_tags

PATH_VARIABLE = "SHELF_PATH"


class ShelfError(Exception):
    """A problem the command line reports to the user without a traceback."""


class BookNotFound(ShelfError):
    def __init__(self, book_id: int) -> None:
        super().__init__(f"no book with id {book_id}")


class UnsupportedVersion(ShelfError):
    def __init__(self, version: object) -> None:
        super().__init__(f"unsupported shelf file version {version}")


# MIGRATIONS[n] turns the records of a version n file into version n + 1 records.
# Every version from 1 up to SCHEMA_VERSION - 1 needs an entry.
MIGRATIONS: dict[int, Callable[[list[dict]], list[dict]]] = {
    1: lambda records: records,  # 1 -> 2: the books are unchanged; only the wrapper is new
    # 2 -> 3: every book gets a ``tags`` list, empty for the books that had none
    2: lambda records: [{**record, "tags": []} for record in records],
}


def parse(data: object) -> list[dict]:
    """The book records of a decoded shelf file, migrated to SCHEMA_VERSION."""
    if isinstance(data, list):
        version, records = 1, data
    elif isinstance(data, dict):
        version, records = data.get("version"), data.get("books")
        if type(version) is not int or not 2 <= version <= SCHEMA_VERSION:
            raise UnsupportedVersion(version)
    else:
        raise ShelfError("invalid shelf file")
    if not isinstance(records, list):
        raise ShelfError("invalid shelf file")
    while version < SCHEMA_VERSION:
        records = MIGRATIONS[version](records)
        version += 1
    return records


def default_path() -> Path:
    """``$SHELF_PATH`` if it is set, otherwise ``~/.shelf.json``."""
    configured = os.environ.get(PATH_VARIABLE)
    return Path(configured).expanduser() if configured else Path.home() / ".shelf.json"


class Store:
    def __init__(self, path: Path | str | None = None) -> None:
        self.path = Path(path) if path is not None else default_path()

    def load(self) -> list[Book]:
        if not self.path.exists():
            return []
        data = json.loads(self.path.read_text(encoding="utf-8"))
        return [Book.from_dict(record) for record in parse(data)]

    def save(self, books: list[Book]) -> None:
        data = {"version": SCHEMA_VERSION, "books": [book.to_dict() for book in books]}
        # Write a temporary file and swap it in, so an interrupted save
        # never leaves a half-written shelf behind.
        temporary = self.path.with_name(self.path.name + ".tmp")
        temporary.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        temporary.replace(self.path)

    def add(
        self,
        title: str,
        author: str,
        status: str = "to-read",
        tags: list[str] | None = None,
    ) -> Book:
        books = self.load()
        next_id = max((book.id for book in books), default=0) + 1
        book = Book(
            id=next_id, title=title, author=author, tags=normalize_tags(tags or [])
        )
        book.move_to(status)
        books.append(book)
        self.save(books)
        return book

    def move(self, book_id: int, status: str) -> Book:
        books = self.load()
        book = find(books, book_id)
        book.move_to(status)
        self.save(books)
        return book

    def remove(self, book_id: int) -> Book:
        books = self.load()
        book = find(books, book_id)
        self.save([other for other in books if other.id != book_id])
        return book


def find(books: list[Book], book_id: int) -> Book:
    for book in books:
        if book.id == book_id:
            return book
    raise BookNotFound(book_id)
