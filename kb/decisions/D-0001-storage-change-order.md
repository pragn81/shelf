---
id: D-0001
title: Version the shelf file (C2) before adding tags (C1)
status: accepted
decided_on: 2026-12-03
---

# D-0001: Version the shelf file (C2) before adding tags (C1)

## Context

Issues #10 (C1, tags) and #11 (C2, file-format versioning) both change what is
stored on disk. `tests/test_store.py` pins the stored fields of a book exactly
(`test_the_file_is_a_json_list_of_books` asserts the key set
`{"id", "title", "author", "status", "added_at", "finished_at"}`), so both
issues must edit that test, and the one that lands second must rebase on it.

Today the file is an unversioned JSON list (`Store.save` in `shelf/store.py`).
`Book.from_dict` is `cls(**data)`, so it rejects unknown fields and cannot tell
file generations apart.

## Options considered

1. **C1 first, then C2.** Tags ship in the unversioned list. A file with tags
   then cannot be told apart from a version 1 file, so C2 would have to guess
   which shape it is reading.
2. **C2 first, then C1.** The version exists before any other change. C1 becomes
   schema version 3 with its own migration from version 2.
3. **Both in one change.** One migration, but one large change that mixes two
   tracks and cannot be reviewed or reverted separately.

## Decision

Option 2. C2 (#11) lands first. C1 (#10) follows as schema version 3, with a
migration from version 2.

## Consequences

- C1's "old files still load" criterion becomes a v2 -> v3 migration, and C1
  must bump `SCHEMA_VERSION`.
- The test that pins a book's stored fields becomes per-version (C2 requires
  this), so C1 adds a version 3 entry instead of editing a single set.
- C1 is blocked until C2 is merged.
