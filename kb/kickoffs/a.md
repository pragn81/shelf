You're working on track A: issue #13 (S4: Export the shelf as CSV or Markdown,
https://github.com/pragn81/shelf/issues/13), then issue #14 (S5: Remove a book,
with confirmation, https://github.com/pragn81/shelf/issues/14), one after the other.
Work only in the worktree at ../shelf-a. Don't edit any other checkout.
Create it with: `git fetch origin && git worktree add ../shelf-a -b s4-export origin/main`.
Branches: `s4-export` for #13, then `s5-remove` for #14. Each is created from a
freshly fetched origin/main, has its own commits and its own PR.

GOAL
`shelf export --format csv|markdown` prints the shelf to stdout (#13). Then
`shelf remove ID --yes` deletes a book and refuses to without `--yes` (#14).

WHAT I ALREADY CHECKED. START FROM HERE, DON'T RE-DERIVE IT
- Commands are discovered automatically: `shelf/commands/__init__.py:18` (`register_all`). A new command is a new file with `register(subparsers)` that sets `handler`. Don't edit `cli.py` or a shared list.
- A handler takes `(args, store)` and returns the exit code: `shelf/cli.py:33`. A `ShelfError` becomes `shelf: error: <message>` on stderr and exit 1: `shelf/cli.py:34`. Bad usage exits 2 through argparse.
- `Book` has these fields, in this order: `id, title, author, status, added_at, finished_at`: `shelf/models.py:17-23`. `to_dict` is `asdict`: `shelf/models.py:30`. `str(book)` is `#<id> [<status>] <title> by <author>`: `shelf/models.py:37`.
- `Store.load` returns books in file order: `shelf/store.py:38-42`. `Store.move` is the model for a mutating method: `shelf/store.py:61`. `find` raises `BookNotFound` ("no book with id N", a `ShelfError`): `shelf/store.py:69-73`.
- Tests subclass `ShelfTestCase`, which gives a temp shelf and `self.shelf(*args)` that runs the real CLI with `SHELF_PATH` and `HOME` pointed at a temp dir: `tests/support.py:24`.
- `search` and `stats` already exist as models for a new command plus a new test file: `shelf/commands/search.py`, `tests/test_search.py`.
- `kb/ACTIVE.md` and `kb/tracks.md` may not be in your worktree yet; they are on another branch. They are not needed for this track.

DO THIS FIRST, BEFORE ANY IMPLEMENTATION: PROVE THE PREMISE
The premise is that a new file in `shelf/commands/` is picked up without editing
anything else. Create `shelf/commands/export.py` with a stub that prints one
line, run `python3 -m shelf export --help` from the worktree, and confirm it
appears under `python3 -m shelf --help`. Do the same for `remove` before #14.
If a command isn't discovered, stop and tell me.

DECISIONS ALREADY MADE. IMPLEMENT THEM, DON'T RE-OPEN THEM
- One issue, one PR. Don't phase #13 or #14 and don't combine them.
- CSV header is hard-coded as `id,title,author,status,added_at,finished_at` (as the issue says), not derived from `Book`: C1 adds `tags` and tags are out of scope for export.
- Use Python's `csv` module for CSV. A Markdown `|` is escaped as `\|`.
- `remove` without `--yes` prints the exact message from the issue to stderr and returns 1. It isn't an error raised as `ShelfError`, because the text must not start with `shelf: error:`.
- `remove` tests compare against `str(book)`, never a hard-coded book line, because C1 (track B) will append `(tags)` to it.
- Id reuse after removing the newest book is accepted, as the issue says. Don't add a counter.

SCOPE
In scope: everything in the acceptance criteria of #13 and #14. For #14, one new
method `Store.remove`, next to `move` in `shelf/store.py`.
Out of scope: writing to a file, JSON export, importing, tags in export, prompts,
undo, removing several books, any change to the stored format.
Report, don't fix: if you find bugs or improvements outside this scope, list them
in your final report. Don't change them in this PR.

REPO RULES THAT WILL FAIL THE BUILD
- Every new behaviour has a test that fails if the change is reverted. Check by reverting the change locally and running the test.
- Standard library only. No dependencies.
- Storage goes through `Store`. A command never opens the shelf file.
- User errors raise `ShelfError`; no tracebacks.
- Never skip, delete or weaken a test to get green.
- The README doesn't list commands; `--help` is the source of truth.
- Don't touch `~/.shelf.json`.

ENVIRONMENT NOTES THAT WILL COST YOU AN HOUR
- `export SHELF_PATH=/tmp/shelf-a.json` for manual runs in this track. Never unset it and never use `~/.shelf.json`.
- Run tests with `python3 -m unittest` from the worktree root (use `python` if that is your Python 3). Tests set their own temp shelf.
- The Stop hook runs `scripts/stop_gate.py` and runs the tests in the project you are in; it blocks you while tests fail.
- Worktree paths are relative: run `git worktree list` before you assume where you are.

COORDINATION WITH OTHER TRACKS
- Track C (C2, #11, worktree ../shelf-c2) rewrites `Store.load` and `Store.save` in `shelf/store.py` and changes the file to `{"version": 2, "books": [...]}`. It owns `shelf/store.py` load/save, `shelf/models.py` (`SCHEMA_VERSION`) and `tests/test_store.py`.
- Track B (C1, #10, worktree ../shelf-c1) owns `shelf/models.py`, `shelf/commands/add.py`, `shelf/commands/list_books.py`, `tests/test_cli.py` and the `Book` line format.
- #13 only adds new files and touches none of those. Do it first.
- #14 adds `Store.remove` in `shelf/store.py`, a file track C owns. Start #14 only after #13 is merged. If I tell you C2 has merged, run `git fetch origin && git merge origin/main` on `s5-remove`, re-run the tests and adapt. If I haven't told you, write `Store.remove` strictly through `self.load()` and `self.save()` and don't touch any other part of the file.
- If you need to change any file another track owns, stop and ask.

IF YOU FIND YOURSELF MAKING DESIGN DECISIONS, STOP AND REPORT
A design decision is anything this prompt and the issue don't settle that another
engineer could reasonably decide differently: data formats, public names, error
behaviour, new dependencies.

DONE WHEN
- [ ] Every acceptance criterion of #13 and of #14 is covered by a test that fails if the change is reverted.
- [ ] `python3 -m unittest` passes, and the Stop gate passes, on each branch.
- [ ] Two PRs against main, one per issue, with "Closes #13" and "Closes #14" in their descriptions.
- [ ] Each PR description says what you ran and what you didn't run.

REPORT BACK
Both PR URLs. The commands you ran and their results. What you didn't run, and
why. Anything you had to decide that the issues didn't settle. Out-of-scope findings.
