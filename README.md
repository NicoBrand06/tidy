# Tidy

**A safe command-line tool that organizes messy folders like Downloads, using simple rules, without ever deleting a file.**

> Status: v1 complete: `plan`, `run`, `undo`, and duplicate detection, with 60 automated tests.

## The problem

Downloads folders quietly fill up with loose files: lecture PDFs, ten versions of a resume, duplicate downloads, old installers. Mine hit about 145 files. I sorted it by hand once, and it refilled within weeks. Finding anything means scrolling, and cleaning up feels risky because you might throw away something you need.

Full problem statement: [PROBLEM.md](PROBLEM.md)

## Who it's for

Students, professionals, and anyone whose files end up scattered and hard to navigate.

## How Tidy works

1. **You write rules once.** A short YAML file says where files go, such as "anything with 'resume' in the name goes to `Career/Resumes`". Start from [example-rules.yaml](example-rules.yaml).
2. **Preview first.** `tidy plan` shows where every file would go. Nothing changes.
3. **Run it.** `tidy run` moves the files. It never overwrites; if a file already exists, it skips it and tells you.
4. **Undo anytime.** Every run is logged, and `tidy undo` puts everything back.
5. **Never delete.** Duplicates and junk go to `_to_delete/` for you to review. Tidy never deletes anything.

## See it in action

A real run on the included demo folder (20 messy files, including exact duplicates):

```text
$ python3 -m tidy plan ~/tidy-demo --rules example-rules.yaml
Using example-rules.yaml. Copy it to rules.yaml to make your own.

Tidy plan for: ~/tidy-demo
Nothing will be moved. This is only a preview.

_to_delete/duplicates/  (3 files)
    Resume (1).pdf  (exact copy of Resume.pdf)
    Resume copy.pdf  (exact copy of Resume.pdf)
    Screenshot 2026-12-01 2.png  (exact copy of Screenshot 2026-12-01.png)

_to_delete/installers/  (2 files)
    SomeApp.dmg
    zoom-installer.pkg

Archives/  (1 file)
    project-files.zip

Career/Resumes/  (3 files)
    Cover Letter - Internship.docx
    Resume.pdf
    Resume_v2_draft.docx

Documents/  (1 file)
    notes.txt

Images/  (2 files)
    IMG_2041.HEIC
    Screenshot 2026-12-01.png

Personal/Finance/  (2 files)
    bank statement oct.pdf
    receipt-headphones.pdf

School/  (4 files)
    Homework 3.docx
    Lecture 4 - Supply Chains.pdf
    Lecture 5 - Lean Basics.pdf
    Syllabus Fall.pdf

Misc/  (2 files)
    budget.xlsx
    mystery-file.abc

Total: 20 files would go into 9 folders.
3 duplicates would be moved (never deleted) to _to_delete/duplicates/ for you to review.

$ python3 -m tidy run ~/tidy-demo --rules example-rules.yaml
Move 20 files? (y/n) y
Moved 20 files.
Log saved to ~/tidy-demo/.tidy/logs/2026-12-09_17-02-11.json

$ python3 -m tidy undo ~/tidy-demo
Last run: 2026-12-09_17-02-11 moved 20 files in ~/tidy-demo
Put 20 files back? (y/n) y
Put back 20 files.
Folders Tidy created are left in place; it never deletes anything.
```

Notice `Resume_v2_draft.docx` was **not** flagged: it has different contents, so it's a different version, not a duplicate.

## Try it yourself (2 minutes)

Requires Python 3 (already on most Macs). One-time setup in Terminal, from the project folder:

```bash
python3 -m venv .venv               # a private Python space just for Tidy
source .venv/bin/activate           # turn it on (do this in each new Terminal window)
pip install -r requirements.txt     # installs PyYAML and pytest
```

Make a safe demo folder and try every command on it:

```bash
python3 demo/make_demo_folder.py                               # creates ~/tidy-demo
python3 -m tidy plan ~/tidy-demo --rules example-rules.yaml    # preview: moves nothing
python3 -m tidy run  ~/tidy-demo --rules example-rules.yaml    # asks "Move N files? (y/n)"
python3 -m tidy undo ~/tidy-demo                               # puts everything back
```

## Using it on your own folders

1. Copy `example-rules.yaml` to `rules.yaml` and edit it. Each rule is a name pattern and a destination; the first match wins. `rules.yaml` stays private (it's git-ignored).
2. `python3 -m tidy plan` previews `~/Downloads` (or pass any folder).
3. `python3 -m tidy run` moves files after you confirm.
4. `python3 -m tidy undo` reverses the last run; run it again to step back further.

**What Tidy promises**
- **Never deletes.** There is no delete code in Tidy, and a test fails if any is added.
- **Never overwrites.** If a file with the same name is already there, Tidy skips it and tells you.
- **Logs every move** to `.tidy/logs/` inside the folder, saved after each move.
- **Duplicates** (byte-for-byte identical, whatever the name) are moved to `_to_delete/duplicates/`. The cleanest name is kept (`Resume.pdf` beats `Resume (1).pdf`); if tied, the oldest. Both files are re-checked right before the move, and `DUPLICATES-LOG.txt` records what each one is a copy of. [Details](docs/plans/step-4-plan.md)

Run the tests (they build fake folders and never touch your real files):

```bash
python3 -m pytest
```

## How it's built

| File | Job |
|---|---|
| `tidy/rules.py` | Reads and checks the rules file |
| `tidy/planner.py` | Decides where each file goes (read-only) |
| `tidy/duplicates.py` | Finds exact copies by SHA-256 fingerprint and picks which to keep |
| `tidy/mover.py` | Moves files safely and writes the log |
| `tidy/undo.py` | Reverses a run from its log |
| `tidy/cli.py` | The command line and its messages |

Each step was planned before it was built; the plans are in [docs/plans/](docs/plans/).

## Scope

| v1 (MVP) | Later |
|---|---|
| Rules file (YAML), first match wins | Watch mode for new downloads |
| `tidy plan`: dry-run preview | Scheduled runs |
| `tidy run`: move, never overwrite | Stats |
| JSON move log and `tidy undo` | Simple GUI |
| Duplicates flagged to `_to_delete/duplicates/` | |
| Unmatched files go to `Misc/` | |

See [docs/roadmap.md](docs/roadmap.md) for the step-by-step plan and [docs/decisions.md](docs/decisions.md) for the reasoning behind each choice.

## How we'll know it works

- After a weekly run, about 20 loose files or fewer remain.
- Nothing is ever lost, deleted, or overwritten.
- Undo always restores every file.

## About

Built by Nico, a Cal Poly Industrial Technology student, as a portfolio project in product thinking and Python.
