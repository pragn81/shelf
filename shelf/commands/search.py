"""shelf search"""

from __future__ import annotations

import argparse

from shelf.store import Store


def register(subparsers) -> None:
    parser = subparsers.add_parser(
        "search", help="find books whose title or author contains TEXT"
    )
    parser.add_argument("text", metavar="TEXT", help="text to look for (ignores case)")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace, store: Store) -> int:
    needle = args.text.casefold()
    matches = [
        book
        for book in store.load()
        if needle in book.title.casefold() or needle in book.author.casefold()
    ]
    if not matches:
        print(f'No books match "{args.text}".')
        return 0
    for book in matches:
        print(book)
    return 0
