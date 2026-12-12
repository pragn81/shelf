"""shelf list [--status STATUS] [--tag TAG]"""

from __future__ import annotations

import argparse

from shelf.models import STATUSES, normalize_tag
from shelf.store import Store


def register(subparsers) -> None:
    parser = subparsers.add_parser("list", help="show the books on your shelf")
    parser.add_argument(
        "--status", choices=STATUSES, help="show only books with this status"
    )
    parser.add_argument("--tag", help="show only books with this tag")
    parser.set_defaults(handler=run, parser=parser)


def run(args: argparse.Namespace, store: Store) -> int:
    wanted = None
    if args.tag is not None:
        wanted = normalize_tag(args.tag)
        if not wanted:
            args.parser.error("tag must not be empty")
    books = store.load()
    if args.status is not None or wanted is not None:
        if args.status is not None:
            books = [book for book in books if book.status == args.status]
        if wanted is not None:
            books = [book for book in books if wanted in book.tags]
        if not books:
            criteria = []
            if args.status is not None:
                criteria.append(f"status {args.status}")
            if args.tag is not None:
                criteria.append(f"tag {args.tag}")
            print(f"No books with {' and '.join(criteria)}.")
            return 0
    elif not books:
        print("Your shelf is empty. Add a book with: shelf add TITLE AUTHOR")
        return 0
    for book in books:
        print(book)
    return 0
