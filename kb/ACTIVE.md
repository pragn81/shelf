# Active work

## Current objective

Prepare shelf for book clubs (S7), starting with tags.

## Next step

Start C2 (#11): version the shelf file. It goes before C1 (#10), which then
becomes schema version 3 with its own migration. See `decisions/D-0001-storage-change-order.md`.

## Active tracks

| Track | Issue | PR | State | Next gate |
| --- | --- | --- | --- | --- |
| C2: file format versioning | #11 | none | open, not started ([D-0001](decisions/D-0001-storage-change-order.md)) | `python3 -m unittest` and the Stop gate pass; per-version field test fails if `Book` changes without `SCHEMA_VERSION` |
| C1: tags | #10 | none | open, waits on C2 ([D-0001](decisions/D-0001-storage-change-order.md)) | same gate; v2 -> v3 migration test; each new behaviour has a test that fails if reverted |
| Architecture doc | none | #7 | open, docs only | review and merge |

## Blockers

- C1 is blocked by C2.

## Links

- Issues: https://github.com/pragn81/shelf/issues/11, https://github.com/pragn81/shelf/issues/10
- PR: https://github.com/pragn81/shelf/pull/7
- Decisions: `kb/decisions/`
