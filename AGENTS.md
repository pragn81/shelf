# shelf

A tiny reading-list CLI in Python 3.10+. Standard library only.

## Read first

1. `kb/ACTIVE.md`: the work in progress and its next gate. Read it before anything else.
2. `kb/decisions/`: why things are the way they are. Do not undo a decision without asking.

## Map

- `shelf/cli.py`: argument parsing, exit codes (0 ok, 1 `ShelfError`, 2 bad usage).
- `shelf/commands/`: one module per command, discovered automatically.
- `shelf/models.py`: `Book`, `STATUSES`.
- `shelf/store.py`: the only code that reads or writes the shelf file; `ShelfError` lives here.
- `tests/support.py`: `ShelfTestCase`, a temp shelf plus a helper that runs the real CLI.
- `scripts/stop_gate.py`: Stop hook (`.claude/settings.json`); runs the tests.
- `kb/`: project memory (active work, decisions).
- GitHub issues: the backlog. Issue titles are in Spanish; code and tests are in English.

## Commands

- Run: `python3 -m shelf --help` (use `python` if that is your Python 3).
- Test: `python3 -m unittest` from the repo root. Add `-v` for names.
- Practice data: `export SHELF_PATH=/tmp/practice-shelf.json`, never your real `~/.shelf.json`.

## Rules for a change

- Standard library only. No dependencies.
- A new command is a new file in `shelf/commands/` with `register(subparsers)`. Do not edit a shared list or `cli.py`.
- Storage goes through `Store`. Commands never open the shelf file themselves.
- User errors raise `ShelfError`; do not print tracebacks.
- Tests set `SHELF_PATH` to a temp file (subclass `ShelfTestCase`). Never touch `~/.shelf.json`.
- Changing the stored shape of a `Book` changes the file format: follow `kb/decisions/`.
- Fix the code, not the tests: never skip, delete or weaken a test to get green.
- README does not list commands; `--help` is the source of truth.

## Done means

- `python3 -m unittest` passes.
- The Stop gate passes (`scripts/stop_gate.py`).
- Every new behaviour has a test that fails if the change is reverted.
