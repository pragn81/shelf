import json

from shelf.models import Book
from shelf.store import Store
from tests.support import ShelfTestCase

SIX_KEYS = {
    "id": 1,
    "title": "Dune",
    "author": "Frank Herbert",
    "status": "to-read",
    "added_at": "2026-01-01T00:00:00+00:00",
    "finished_at": None,
}


class BookTagsTest(ShelfTestCase):
    def test_a_book_without_tags_loads_with_an_empty_list(self):
        self.assertEqual(Book.from_dict(dict(SIX_KEYS)).tags, [])

    def test_the_line_has_no_suffix_without_tags(self):
        self.assertEqual(str(Book.from_dict(dict(SIX_KEYS))), "#1 [to-read] Dune by Frank Herbert")

    def test_the_line_lists_the_tags(self):
        book = Book.from_dict({**SIX_KEYS, "tags": ["sci-fi", "classics"]})
        self.assertEqual(str(book), "#1 [to-read] Dune by Frank Herbert (sci-fi, classics)")

    def test_store_add_normalises_tags(self):
        store = Store(self.shelf_path)
        book = store.add("Dune", "Frank Herbert", tags=[" Sci-Fi ", "classics", "SCI-FI"])

        self.assertEqual(book.tags, ["sci-fi", "classics"])
        self.assertEqual(Store(self.shelf_path).load()[0].tags, ["sci-fi", "classics"])
        data = json.loads(self.shelf_path.read_text(encoding="utf-8"))
        self.assertEqual(data["books"][0]["tags"], ["sci-fi", "classics"])


class AddTagCommandTest(ShelfTestCase):
    def test_add_with_repeated_tags_prints_them(self):
        result = self.shelf("add", "Dune", "Frank Herbert", "--tag", "Sci-Fi", "--tag", "classics")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout, "Added #1 [to-read] Dune by Frank Herbert (sci-fi, classics)\n"
        )

    def test_an_empty_tag_is_a_usage_error_and_saves_nothing(self):
        for tag in ("", "  "):
            with self.subTest(tag=tag):
                result = self.shelf("add", "Dune", "Frank Herbert", "--tag", "ok", "--tag", tag)

                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertTrue(result.stderr.endswith("shelf add: error: tag must not be empty\n"))
                self.assertFalse(self.shelf_path.exists())


class ListTagCommandTest(ShelfTestCase):
    def setUp(self):
        super().setUp()
        self.shelf("add", "Dune", "Frank Herbert", "--tag", "sci-fi", "--tag", "classics")
        self.shelf("add", "Kindred", "Octavia E. Butler", "--status", "reading", "--tag", "sci-fi")
        self.shelf("add", "Emma", "Jane Austen")

    def test_list_shows_tags_and_no_suffix_for_untagged_books(self):
        self.assertEqual(self.shelf("list").stdout.splitlines(), [
            "#1 [to-read] Dune by Frank Herbert (sci-fi, classics)",
            "#2 [reading] Kindred by Octavia E. Butler (sci-fi)",
            "#3 [to-read] Emma by Jane Austen",
        ])

    def test_tag_filter_is_normalised(self):
        result = self.shelf("list", "--tag", " SCI-FI ")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(result.stdout.splitlines()), 2)
        self.assertNotIn("Emma", result.stdout)

    def test_tag_and_status_must_both_match(self):
        result = self.shelf("list", "--tag", "sci-fi", "--status", "reading")

        self.assertEqual(result.stdout, "#2 [reading] Kindred by Octavia E. Butler (sci-fi)\n")

    def test_no_match_for_a_tag(self):
        self.assertEqual(self.shelf("list", "--tag", "X").stdout, "No books with tag X.\n")

    def test_no_match_for_status_and_tag(self):
        result = self.shelf("list", "--status", "done", "--tag", "x")

        self.assertEqual(result.stdout, "No books with status done and tag x.\n")

    def test_the_tag_excludes_books_that_match_the_status(self):
        result = self.shelf("list", "--status", "reading", "--tag", "classics")

        self.assertEqual(result.stdout, "No books with status reading and tag classics.\n")

    def test_an_empty_filter_tag_is_a_usage_error(self):
        for tag in ("", "  "):
            with self.subTest(tag=tag):
                result = self.shelf("list", "--tag", tag)

                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertTrue(result.stderr.endswith("shelf list: error: tag must not be empty\n"))

    def test_an_empty_shelf_without_filters_is_unchanged(self):
        self.shelf_path.unlink()
        self.assertIn("Your shelf is empty", self.shelf("list").stdout)
