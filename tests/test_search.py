from tests.support import ShelfTestCase


class SearchCommandTest(ShelfTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf(
            "add", "One Hundred Years of Solitude", "Gabriel García Márquez", "--status", "reading"
        )
        self.shelf("add", "Kindred", "Octavia E. Butler")

    def test_matches_the_title(self):
        result = self.shelf("search", "dun")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "#1 [to-read] Dune by Frank Herbert\n")

    def test_matches_the_author(self):
        result = self.shelf("search", "butler")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "#3 [to-read] Kindred by Octavia E. Butler\n")

    def test_ignores_case_including_accented_letters(self):
        result = self.shelf("search", "GARCÍA")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout,
            "#2 [reading] One Hundred Years of Solitude by Gabriel García Márquez\n",
        )

    def test_several_matches_keep_the_order_of_list(self):
        result = self.shelf("search", "e")

        listed = self.shelf("list").stdout
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, listed)

    def test_no_match_says_so_and_succeeds(self):
        result = self.shelf("search", "zzz")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, 'No books match "zzz".\n')

    def test_missing_text_is_a_usage_error(self):
        result = self.shelf("search")

        self.assertEqual(result.returncode, 2)

    def test_search_does_not_modify_the_shelf_file(self):
        before = self.shelf_path.read_bytes()

        self.shelf("search", "dune")
        self.shelf("search", "zzz")

        self.assertEqual(self.shelf_path.read_bytes(), before)
