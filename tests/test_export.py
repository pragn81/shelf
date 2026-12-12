import csv
import io
import json

from tests.support import ShelfTestCase

HEADER = ["id", "title", "author", "status", "added_at", "finished_at"]


def read_csv(text: str) -> list[list[str]]:
    return list(csv.reader(io.StringIO(text, newline="")))


class ExportCsvTest(ShelfTestCase):
    def test_header_then_one_row_per_book_in_id_order(self):
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf("add", "Kindred", "Octavia E. Butler", "--status", "reading")

        result = self.shelf("export", "--format", "csv")

        self.assertEqual(result.returncode, 0, result.stderr)
        rows = read_csv(result.stdout)
        self.assertEqual(rows[0], HEADER)
        self.assertEqual([row[:4] for row in rows[1:]], [
            ["1", "Dune", "Frank Herbert", "to-read"],
            ["2", "Kindred", "Octavia E. Butler", "reading"],
        ])
        self.assertTrue(rows[1][4])  # added_at is filled in

    def test_missing_finished_at_is_an_empty_cell(self):
        self.shelf("add", "Dune", "Frank Herbert")

        rows = read_csv(self.shelf("export", "--format", "csv").stdout)

        self.assertEqual(rows[1][5], "")

    def test_finished_at_is_exported_when_present(self):
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf("finish", "1")

        rows = read_csv(self.shelf("export", "--format", "csv").stdout)

        self.assertNotEqual(rows[1][5], "")
        self.assertNotEqual(rows[1][5], "None")

    def test_commas_quotes_and_line_breaks_survive(self):
        title = 'Hello, "World"\nsecond line'
        author = 'Doe, "Jane"\nX'
        self.shelf("add", title, author)

        result = self.shelf("export", "--format", "csv")

        rows = read_csv(result.stdout)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1][1], title)
        self.assertEqual(rows[1][2], author)

    def test_rows_come_out_in_id_order_even_if_the_file_does_not(self):
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf("add", "Kindred", "Octavia E. Butler")
        data = json.loads(self.shelf_path.read_text())
        books = data["books"] if isinstance(data, dict) else data
        books.reverse()
        self.shelf_path.write_text(json.dumps(data))

        rows = read_csv(self.shelf("export", "--format", "csv").stdout)

        self.assertEqual([row[0] for row in rows[1:]], ["1", "2"])

    def test_empty_shelf_prints_only_the_header(self):
        result = self.shelf("export", "--format", "csv")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, ",".join(HEADER) + "\n")


class ExportMarkdownTest(ShelfTestCase):
    def test_table_with_header_separator_and_rows_in_id_order(self):
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf("add", "Kindred", "Octavia E. Butler", "--status", "reading")

        result = self.shelf("export", "--format", "markdown")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.splitlines(),
            [
                "| ID | Title | Author | Status |",
                "| --- | --- | --- | --- |",
                "| 1 | Dune | Frank Herbert | to-read |",
                "| 2 | Kindred | Octavia E. Butler | reading |",
            ],
        )

    def test_pipes_are_escaped(self):
        self.shelf("add", "A|B", "C|D")

        result = self.shelf("export", "--format", "markdown")

        self.assertEqual(
            result.stdout.splitlines()[2], "| 1 | A\\|B | C\\|D | to-read |"
        )

    def test_empty_shelf_prints_header_and_separator_only(self):
        result = self.shelf("export", "--format", "markdown")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout,
            "| ID | Title | Author | Status |\n| --- | --- | --- | --- |\n",
        )


class ExportUsageTest(ShelfTestCase):
    def test_format_is_required(self):
        self.assertEqual(self.shelf("export").returncode, 2)

    def test_unknown_format_is_a_usage_error(self):
        self.assertEqual(self.shelf("export", "--format", "json").returncode, 2)

    def test_export_does_not_modify_the_shelf_file(self):
        self.shelf("add", "Dune", "Frank Herbert")
        before = self.shelf_path.read_bytes()

        self.shelf("export", "--format", "csv")
        self.shelf("export", "--format", "markdown")

        self.assertEqual(self.shelf_path.read_bytes(), before)
