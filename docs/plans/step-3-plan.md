# Step 3 plan: `tidy undo` puts files back

**Goal:** `python3 -m tidy undo ~/Downloads` reverses the most recent run that hasn't been undone yet, using its log.

## Files

| File | Change |
|---|---|
| `tidy/undo.py` (new) | Finds the newest log, moves each file back, records the undo in the log |
| `tidy/cli.py` | Adds the `undo` command with a y/n confirmation (`--yes` skips it). Undo doesn't need a rules file |
| `tests/test_undo.py` (new) | Tests on a fake folder, including a full run-then-undo round trip |

## Behavior

- Picks the newest log in `<folder>/.tidy/logs/` that has no `undone` section. Running undo again steps back one more run, like Undo in any app.
- Moves files back in reverse order: each `to` goes back to its `from`.
- **Never overwrites:** if a new file now sits where the old one was, that file is skipped and reported.
- If a file was moved or renamed since the run, it's skipped and reported (nothing to put back).
- The log is kept (never deleted). Undo adds an `undone` section saying what was restored and what was skipped, saved after every move.
- Folders that `run` created are left in place, even when empty. Tidy doesn't delete anything, including folders.

## Done when
Tests show: run then undo returns the folder to exactly how it started; a clash on the way back is skipped and nothing is overwritten; a missing file is reported; a second undo steps back to the earlier run; "n" changes nothing; no logs gives a clear message.
