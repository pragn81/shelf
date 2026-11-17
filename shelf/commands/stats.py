"""shelf stats"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone

from shelf.models import Book
from shelf.store import Store


@dataclass(frozen=True)
class Stats:
    to_read: int = 0
    reading: int = 0
    done: int = 0
    finished_this_year: int = 0

    def lines(self) -> list[str]:
        return [
            f"to-read: {self.to_read}",
            f"reading: {self.reading}",
            f"done: {self.done}",
            f"finished this year: {self.finished_this_year}",
        ]


def register(subparsers) -> None:
    parser = subparsers.add_parser("stats", help="count your books by status")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace, store: Store) -> int:
    for line in count(store.load()).lines():
        print(line)
    return 0


def count(books: list[Book], now: datetime | None = None) -> Stats:
    """Count books per status, plus the done books finished in the UTC year of ``now``.

    Books whose status is not to-read, reading or done are not counted anywhere.
    ``now`` is a datetime and defaults to the current time; timestamps are
    compared in UTC.
    """
    if now is None:
        now = datetime.now(timezone.utc)
    this_year = _utc(now).year

    def with_status(status: str) -> list[Book]:
        return [book for book in books if book.status == status]

    done = with_status("done")
    return Stats(
        to_read=len(with_status("to-read")),
        reading=len(with_status("reading")),
        done=len(done),
        finished_this_year=sum(
            1 for book in done if _year(book.finished_at) == this_year
        ),
    )


def _year(timestamp: object) -> int | None:
    """The UTC year of the timestamp, or None if it is missing or unreadable."""
    if not isinstance(timestamp, str):
        return None
    try:
        return _utc(datetime.fromisoformat(timestamp)).year
    except ValueError:
        return None


def _utc(moment: datetime) -> datetime:
    # A timestamp without an offset is taken to be UTC, like the ones we save.
    if moment.tzinfo is None:
        return moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc)
