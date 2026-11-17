import argparse
import io
import json
from contextlib import redirect_stdout
from datetime import datetime, timezone

from shelf.commands.stats import Stats, count, run
from shelf.store import Store
from tests.support import ShelfTestCase

JUNE_2026 = datetime(2026, 6, 1, tzinfo=timezone.utc)


def book(book_id, status, finished_at=None):
    return {
        "id": book_id,
        "title": f"Book {book_id}",
        "author": "Someone",
        "status": status,
        "added_at": "2001-01-01T00:00:00+00:00",
        "finished_at": finished_at,
    }


class StatsTestCase(ShelfTestCase):
    def write_shelf(self, records):
        self.shelf_path.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")

    def count(self, records, now):
        self.write_shelf(records)
        return count(Store(self.shelf_path).load(), now)


class CountTest(StatsTestCase):
    def test_counts_each_status_and_books_finished_this_year(self):
        result = self.count([
            book(1, "to-read"),
            book(2, "to-read"),
            book(3, "reading"),
            book(4, "done", "2026-01-10T09:00:00+00:00"),
            book(5, "done", "2026-05-01T18:30:00+00:00"),
            book(6, "done", "2025-12-31T23:59:59+00:00"),
        ], now=JUNE_2026)

        self.assertEqual(result, Stats(to_read=2, reading=1, done=3, finished_this_year=2))

    def test_the_year_boundary_is_midnight_utc(self):
        result = self.count([
            book(1, "done", "2025-12-31T23:59:59+00:00"),
            book(2, "done", "2026-01-01T00:00:00+00:00"),
        ], now=datetime(2026, 1, 1, tzinfo=timezone.utc))

        self.assertEqual(result.done, 2)
        self.assertEqual(result.finished_this_year, 1)

    def test_timestamps_with_other_offsets_are_compared_in_utc(self):
        # 2025-12-31T23:30:00 in UTC: last year, although the local date is 2026.
        ahead_of_utc = self.count(
            [book(1, "done", "2026-01-01T00:30:00+01:00")], now=JUNE_2026
        )
        # 2026-01-01T01:00:00 in UTC: this year, although the local date is 2025.
        behind_utc = self.count(
            [book(1, "done", "2025-12-31T20:00:00-05:00")], now=JUNE_2026
        )

        self.assertEqual(ahead_of_utc.finished_this_year, 0)
        self.assertEqual(behind_utc.finished_this_year, 1)

    def test_a_book_finished_last_year_does_not_count(self):
        result = self.count(
            [book(1, "done", "2025-07-15T12:00:00+00:00")], now=JUNE_2026
        )

        self.assertEqual(result.done, 1)
        self.assertEqual(result.finished_this_year, 0)

    def test_an_unknown_status_is_not_counted_anywhere(self):
        result = self.count([
            book(1, "reading"),
            book(2, "foo", "2026-03-01T00:00:00+00:00"),
            book(3, "Done", "2026-03-01T00:00:00+00:00"),
        ], now=JUNE_2026)

        self.assertEqual(result, Stats(reading=1))

    def test_a_done_book_without_finished_at_counts_as_done_only(self):
        result = self.count([book(1, "done", None)], now=JUNE_2026)

        self.assertEqual(result.done, 1)
        self.assertEqual(result.finished_this_year, 0)


class RunTest(StatsTestCase):
    def test_a_book_finished_now_counts_as_this_year(self):
        store = Store(self.shelf_path)
        store.add("Dune", "Frank Herbert", "done")
        output = io.StringIO()

        with redirect_stdout(output):
            exit_code = run(argparse.Namespace(), store)

        self.assertEqual(exit_code, 0)
        self.assertEqual(output.getvalue().splitlines(), [
            "to-read: 0",
            "reading: 0",
            "done: 1",
            "finished this year: 1",
        ])


class StatsCommandTest(StatsTestCase):
    def test_an_empty_shelf_shows_four_zeros(self):
        result = self.shelf("stats")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout,
            "to-read: 0\nreading: 0\ndone: 0\nfinished this year: 0\n",
        )

    def test_prints_exactly_four_lines_in_order(self):
        self.write_shelf([
            book(1, "to-read"),
            book(2, "to-read"),
            book(3, "reading"),
            book(4, "done", "2001-03-01T00:00:00+00:00"),
        ])

        result = self.shelf("stats")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "to-read: 2",
            "reading: 1",
            "done: 1",
            "finished this year: 0",
        ])

    def test_stats_does_not_modify_the_shelf_file(self):
        self.write_shelf([book(1, "done", "2001-03-01T00:00:00+00:00"), book(2, "reading")])
        before = self.shelf_path.read_bytes()

        result = self.shelf("stats")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.shelf_path.read_bytes(), before)
