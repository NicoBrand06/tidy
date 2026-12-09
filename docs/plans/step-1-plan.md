# Step 1 plan: `tidy plan` with a rules file

**Goal:** `python3 -m tidy plan ~/Downloads` reads a YAML rules file and prints where every file would go, grouped by destination. It still moves nothing.

## Files

| File | Job |
|---|---|
| `tidy/__main__.py` | Lets you run `python3 -m tidy` |
| `tidy/cli.py` | Reads the command line (`plan <folder> --rules FILE`) and prints the result |
| `tidy/rules.py` | Loads and checks the YAML rules file; finds the first rule that matches a file name |
| `tidy/planner.py` | Looks at a folder and builds the plan: which file goes to which destination |
| `tests/` | pytest tests that build a fake folder in a temp directory. Never your real Downloads |
| `requirements.txt` | PyYAML (to read rules) and pytest (to run tests) |

The step 0 `tidy.py` is replaced by the `tidy/` package. The old preview is still in git history.

## Behavior

- Rules are checked top to bottom; the first `match` (case-insensitive regex on the file name) wins.
- No match goes to the `fallback` folder (`Misc`).
- `skip` patterns (like `.DS_Store`, `*.app`), hidden files and subfolders are left alone.
- Which rules file: `--rules FILE` if given; otherwise `rules.yaml` in the current folder; otherwise `example-rules.yaml`, with a note saying so.
- A broken rules file (bad regex, missing `dest`) gives a clear error that names the rule, not a Python crash.

## Done when

- Tests pass, covering: first match wins, case-insensitive, fallback, skips, bad rules file errors, and that the folder is unchanged after `plan`.
- Running it on a generated fake Downloads shows the expected grouping.

## Not in this step

Moving files (step 2), move log and undo (step 3), duplicates (step 4).
