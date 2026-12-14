# Roadmap

Each step ships something that runs and is tested before the next one starts. Tests always use a generated fake folder, never a real Downloads folder.

## v1 (MVP): rules-based, safe, undoable

| Step | What it does | Status |
|---|---|---|
| 0 | Dry-run preview by file type (`tidy.py`), to prove the basic loop | Done |
| 1 | Load rules from YAML; `tidy plan <folder>` previews by destination | Done |
| 2 | `tidy run <folder>`: move files, never overwrite, skip and report clashes | Done |
| 3 | JSON move log for every run (done in step 2); `tidy undo` reverses the last run | Done |
| 4 | Duplicate detection by file hash; extra copies flagged to `_to_delete/duplicates/` | Done |
| 5 | Polish: clear errors, demo folder, README demo | Done |
| 6 | One-line install (`install.sh`) and guided mode (`tidy` asks questions) | Done |
| 7 | Arrow-key folder picker, smarter built-in sorting, correct the plan before it runs | Done |
| 8 | Browser page (`tidy web`) opened by a clickable Mac app; README rewritten as a product story | Done |

**v1 is feature-complete as of 2026-12-09.** It's done when a user can plan, run, and undo a sort of their Downloads folder, about 20 or fewer loose files remain, and no file is ever lost.

## Later (v2+)

- Watch mode that files new downloads automatically
- Scheduled runs
- Stats about what was organized
- A signed Mac app with no Terminal window
- Windows support
- Remember corrections, so a file you moved by hand goes there automatically next time
