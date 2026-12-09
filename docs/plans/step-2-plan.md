# Step 2 plan: `tidy run` moves files safely

**Goal:** `python3 -m tidy run ~/Downloads` shows the plan, asks "Move N files? (y/n)", then moves each file into its destination folder. It never overwrites, never deletes, and logs every move.

## Why the log is in this step
The hard rule says every move must be logged. So `run` writes the log from day one; step 3 adds `tidy undo`, which reads it.

## Files

| File | Change |
|---|---|
| `tidy/mover.py` (new) | Carries out a plan: makes folders, moves files, skips clashes, writes the log |
| `tidy/cli.py` | Adds the `run` command with a y/n confirmation (`--yes` skips the question) |
| `tidy/planner.py` | Ignores Tidy's own files: the `.tidy/` log folder and the old prototype's `_organize_log.json` |
| `tidy/rules.py` | Rejects destinations that would leave the folder (like `../` or `/Users/...`) |
| `tests/test_mover.py` (new) | Tests on a fake folder |

## Behavior

- Each file goes to `<folder>/<dest>/<file name>`. Missing folders are created.
- If a file with that name is already there, the file is **skipped and reported**, never overwritten.
- Log: `<folder>/.tidy/logs/<date-time>.json`, listing each move (`from`, `to`) plus skipped files. It's saved after every single move, so even a crash halfway leaves an accurate record.
- Answering anything but `y` cancels with nothing moved.

## Done when
Tests show: files land in the right folders; a clash is skipped and the original is untouched; the file count before and after is the same; the log matches what actually moved; "n" moves nothing; bad destinations are rejected.
