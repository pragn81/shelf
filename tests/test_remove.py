from tests.support import ShelfTestCase


class RemoveCommandTest(ShelfTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf("add", "Kindred", "Octavia E. Butler")
        self.shelf("add", "Solaris", "Stanislaw Lem")

    def line_of(self, book_id: int) -> str:
        """The book line as `shelf list` prints it, whatever its format."""
        for line in self.shelf("list").stdout.splitlines():
            if line.startswith(f"#{book_id} "):
                return line
        self.fail(f"book {book_id} is not on the shelf")

    def test_remove_with_yes_deletes_and_reports_the_book(self):
        line = self.line_of(2)

        result = self.shelf("remove", "2", "--yes")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, f"Removed {line}\n")
        self.assertNotIn("#2 ", self.shelf("list").stdout)

    def test_remaining_books_keep_their_ids(self):
        first, third = self.line_of(1), self.line_of(3)

        self.shelf("remove", "2", "--yes")

        self.assertEqual(self.shelf("list").stdout, f"{first}\n{third}\n")

    def test_without_yes_nothing_is_removed(self):
        line = self.line_of(2)
        before = self.shelf_path.read_bytes()

        result = self.shelf("remove", "2")

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertEqual(
            result.stderr,
            f"Would remove {line}. Run again with --yes to confirm.\n",
        )
        self.assertEqual(self.line_of(2), line)
        self.assertEqual(self.shelf_path.read_bytes(), before)

    def test_unknown_id_is_an_error_with_or_without_yes(self):
        before = self.shelf_path.read_bytes()

        for args in (("remove", "42"), ("remove", "42", "--yes")):
            with self.subTest(args=args):
                result = self.shelf(*args)

                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, "")
                self.assertEqual(result.stderr, "shelf: error: no book with id 42\n")
                self.assertEqual(self.shelf_path.read_bytes(), before)

    def test_id_is_required_and_must_be_a_number(self):
        self.assertEqual(self.shelf("remove").returncode, 2)
        self.assertEqual(self.shelf("remove", "abc", "--yes").returncode, 2)

    def test_removing_the_last_book_leaves_an_empty_shelf(self):
        for book_id in ("1", "2", "3"):
            self.assertEqual(self.shelf("remove", book_id, "--yes").returncode, 0)

        self.assertEqual(self.shelf("list").returncode, 0)
        self.assertNotIn("#", self.shelf("list").stdout)
