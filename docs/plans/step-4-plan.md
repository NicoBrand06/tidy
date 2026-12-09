# Step 4 plan: flag duplicates, with failsafes

**Goal:** files with identical contents are found automatically. One copy is kept and sorted as normal; every extra copy is moved to `_to_delete/duplicates/` for you to review. Nothing is ever deleted.

## How a duplicate is decided
- Same contents, byte for byte, checked with a SHA-256 fingerprint (hash). File names don't matter.
- Only files of the same size are hashed, which keeps it fast even with big installers.

## Which copy is kept
1. The cleanest name wins: no copy markers like ` (1)`, ` 2` or ` copy` before the extension.
2. If several names are equally clean, the oldest file wins.
3. If they're still tied, the shorter name, then alphabetical order, so the result is always the same.

## Failsafes (nothing can be lost)
1. **No delete code exists.** Extra copies are only *moved*, same as every other file. A test scans Tidy's code for delete calls.
2. **Re-checked right before moving.** Just before an extra copy moves, Tidy fingerprints it again *and* checks that the kept copy still exists with the same contents. If anything changed, the file is skipped and reported.
3. **Never overwrites.** Same rule as every move.
4. **Logged and undoable.** Each duplicate move goes in the JSON log with `duplicate_of`, and `tidy undo` puts it back like any other file.
5. **Documented in plain English.** `_to_delete/duplicates/DUPLICATES-LOG.txt` gets a line for every copy moved: what it is, which file it's a copy of, and where that file is. Undo adds a line too.
6. **A note in the folder.** `_to_delete/README.txt` explains that Tidy deleted nothing and that you decide what to delete. It's written once and never overwritten.
7. **Visible in the preview.** `tidy plan` lists each extra copy with "copy of ..." before anything moves.

## Files
| File | Change |
|---|---|
| `tidy/duplicates.py` (new) | Fingerprints files, groups exact copies, picks the copy to keep |
| `tidy/planner.py` | Sends extra copies to `_to_delete/duplicates`; remembers which file each is a copy of |
| `tidy/mover.py` | Re-checks before moving a duplicate; logs `duplicate_of`; writes the text log and README |
| `tidy/undo.py` | Notes undone duplicates in the text log |
| `tidy/cli.py` | Shows "copy of ..." in the preview |
| `tests/test_duplicates.py` (new) | Tests on a fake folder |
