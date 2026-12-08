# Tracks

A track is work that one session can do in one worktree without editing files
another track owns. One issue, one PR. Merge order for C1/C2 comes from
[D-0001](decisions/D-0001-storage-change-order.md).

Not a track: **#15 (S7)**. It is a discussion issue and no code is allowed in it
until a human picks an option. See "Not tracks" below.

## Merge order

An arrow means "merges before". A solid arrow is a hard constraint. A dashed
arrow is a recommendation.

```mermaid
flowchart LR
    C2["T1 · C2 #11<br/>version the file"] --> C1["T2 · C1 #10<br/>tags (schema v3)"]
    C2 -.-> S5["T3 · S5 #14<br/>remove"]
    S4["T4 · S4 #13<br/>export"]
```

## Priority

`priority = (business value + time criticality + risk reduction) / effort`.
Each score is 1 to 10. Effort is S = 2, M = 3, L = 5 (sizes from the issue
analysis). Priority says which track to start first. It does not override a
merge constraint, so T2 waits for T1 whatever its score.

| Track | Value | Time | Risk | Effort | Priority |
| --- | --- | --- | --- | --- | --- |
| T1 C2 | 5 | 8 | 9 | M = 3 | 7.3 |
| T3 S5 | 5 | 2 | 2 | S = 2 | 4.5 |
| T4 S4 | 4 | 2 | 1 | S = 2 | 3.5 |
| T2 C1 | 8 | 5 | 2 | L = 5 | 3.0 |

## T1: C2, version the shelf file (#11)

- **Issues:** #11
- **Owns:** `shelf/store.py` (`load`, `save`, migration, unknown-version error), `shelf/models.py` (`SCHEMA_VERSION`), `tests/test_store.py`, the new version 1 fixture under `tests/`
- **Merge constraints:** merges first. It blocks T2 (D-0001). T3 should merge after it.
- **Value 5:** users see no new feature, but every later format change depends on it.
- **Time criticality 8:** it is the stated next step in `ACTIVE.md` and it blocks the book-club objective.
- **Risk reduction 9:** today an older `shelf` can misread or overwrite a newer file without noticing.
- **Effort M:** a migration, a new error and a per-version test, all in files that already exist.

## T2: C1, tag books (#10)

- **Issues:** #10
- **Owns:** `shelf/models.py` (`tags`, `Book.__str__`, `SCHEMA_VERSION` to 3), `shelf/store.py` (`Store.add`, v2 to v3 migration), `shelf/commands/add.py`, `shelf/commands/list_books.py`, `tests/test_cli.py`, `tests/test_store.py`
- **Merge constraints:** merges after T1 and rebases on it. It is schema version 3 with a migration from version 2.
- **Value 8:** it is the first user-visible step toward book clubs.
- **Time criticality 5:** it is the current objective, but T1 gates it and nothing else waits on it.
- **Risk reduction 2:** it adds a format migration, so it creates risk instead of removing it.
- **Effort L:** it touches the model, the store, two commands and two test files, and changes the printed book line.

## T3: S5, remove a book (#14)

- **Issues:** #14
- **Owns:** `shelf/commands/remove.py` (new), `tests/test_remove.py` (new). It also adds one method, `Store.remove`, next to `move` in `shelf/store.py`.
- **Merge constraints:** recommended after T1. `store.py` is T1's file, and `remove` saves through the versioned `save`. No constraint against T2. Its tests should compare against `str(book)`, not a hard-coded line, so the `(tags)` suffix from T2 does not break them.
- **Value 5:** a mistaken book can finally be removed.
- **Time criticality 2:** nothing waits on it and no date forces it.
- **Risk reduction 2:** the confirmation guard keeps a destructive command safe, but the risk it addresses is new.
- **Effort S:** one new command and one small store method.

## T4: S4, export as CSV or Markdown (#13)

- **Issues:** #13
- **Owns:** `shelf/commands/export.py` (new), `tests/test_export.py` (new)
- **Merge constraints:** none. It only adds new files and reads `Book`. The CSV header is hard-coded and tags are out of scope.
- **Value 4:** it helps people who want a spreadsheet or Markdown copy, which is useful but not central.
- **Time criticality 2:** nothing depends on it.
- **Risk reduction 1:** it removes no risk, though it gives a readable copy of the data.
- **Effort S:** one new command and one new test file.

## Not tracks

- **#15 (S7), make shelf more useful for book clubs:** not ready. It needs a comment with questions and options, then a human decision, and it forbids code. Its outcome may create new issues, and those become tracks once they exist.
- **PR #7 (architecture doc):** docs only, with no issue, so it is outside this plan.
