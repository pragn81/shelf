"""shelf remove ID --yes"""

from __future__ import annotations

import argparse
import sys

from shelf.store import Store, find


def register(subparsers) -> None:
    parser = subparsers.add_parser(
        "remove", help="delete a book from your shelf (needs --yes)"
    )
    parser.add_argument("id", type=int, help="the book id shown by 'shelf list'")
    parser.add_argument(
        "--yes", action="store_true", help="confirm that you want to delete the book"
    )
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace, store: Store) -> int:
    if not args.yes:
        # Looks the book up first, so an unknown id is the usual ShelfError.
        book = find(store.load(), args.id)
        print(
            f"Would remove {book}. Run again with --yes to confirm.",
            file=sys.stderr,
        )
        return 1
    book = store.remove(args.id)
    print(f"Removed {book}")
    return 0
