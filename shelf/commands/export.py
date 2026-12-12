"""shelf export"""

from __future__ import annotations

import argparse
import csv
import sys

from shelf.store import Store

CSV_COLUMNS = ("id", "title", "author", "status", "added_at", "finished_at")
MARKDOWN_COLUMNS = ("ID", "Title", "Author", "Status")


def register(subparsers) -> None:
    parser = subparsers.add_parser(
        "export", help="print your shelf as CSV or Markdown"
    )
    parser.add_argument(
        "--format",
        required=True,
        choices=("csv", "markdown"),
        help="output format",
    )
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace, store: Store) -> int:
    books = sorted(store.load(), key=lambda book: book.id)
    if args.format == "csv":
        _write_csv(books)
    else:
        _write_markdown(books)
    return 0


def _write_csv(books) -> None:
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(CSV_COLUMNS)
    for book in books:
        data = book.to_dict()
        writer.writerow([data[name] for name in CSV_COLUMNS])  # None -> empty cell


def _write_markdown(books) -> None:
    print("| " + " | ".join(MARKDOWN_COLUMNS) + " |")
    print("| " + " | ".join("---" for _ in MARKDOWN_COLUMNS) + " |")
    for book in books:
        cells = (book.id, book.title, book.author, book.status)
        print("| " + " | ".join(_escape(str(cell)) for cell in cells) + " |")


def _escape(text: str) -> str:
    return text.replace("|", "\\|")
