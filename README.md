# Tidy

**A safe command-line tool that organizes messy folders like Downloads, using simple rules, without ever deleting a file.**

> Status: v1 complete: `plan`, `run`, `undo`, duplicate detection, a one-line installer, and an arrow-key guided mode, with 90+ automated tests.

## Install (one line)

Open Terminal, paste this, and press Return:

```bash
curl -fsSL https://raw.githubusercontent.com/NicoBrand06/tidy/main/install.sh | bash
```

Then type `tidy`. You don't need to type any paths or write any rules:

```text
Which folder should I tidy?  (↑/↓ to move, Enter to choose, q to go back)
 › Downloads
   Desktop
   Documents
   Practice folder (fake files, safe to try)
   Another folder... (type or drag one in)
```

Tidy sorts everything into sensible folders on its own (School, Career/Resumes, Images, Videos, Spreadsheets, and so on) and shows you the plan. If something's in the wrong place, pick **Change where a file goes**, choose the file and its new home with the arrow keys, and keep fixing until it looks right. Nothing moves until you pick **Looks good**.

Needs Python 3.9+, which most Macs already have. Running the line again updates Tidy. [What the installer does](#what-the-installer-does)

## The problem

Downloads folders quietly fill up with loose files: lecture PDFs, ten versions of a resume, duplicate downloads, old installers. Mine hit about 145 files. I sorted it by hand once, and it refilled within weeks. Finding anything means scrolling, and cleaning up feels risky because you might throw away something you need.

Full problem statement: [PROBLEM.md](PROBLEM.md)

## Who it's for

Students, professionals, and anyone whose files end up scattered and hard to navigate.

## How Tidy works

1. **Rules say where files go.** A short YAML file, such as "anything with 'resume' in the name goes to `Career/Resumes`". Tidy ships with [example rules](tidy/example-rules.yaml); `tidy rules` gives you your own copy to edit.
2. **Preview first.** `tidy plan` shows where every file would go. Nothing changes.
3. **Run it.** `tidy run` moves the files. It never overwrites; if a file already exists, it skips it and tells you.
4. **Undo anytime.** Every run is logged, and `tidy undo` puts everything back.
5. **Never delete.** Duplicates and junk go to `_to_delete/` for you to review. Tidy never deletes anything.

## See it in action

A real run on the included demo folder (20 messy files, including exact duplicates):

```text
$ tidy plan ~/tidy-demo
Using Tidy's example rules. Run `tidy rules` to make your own.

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

Spreadsheets/  (1 file)
    budget.xlsx

Misc/  (1 file)
    mystery-file.abc

Total: 20 files would go into 10 folders.
3 duplicates would be moved (never deleted) to _to_delete/duplicates/ for you to review.

$ tidy run ~/tidy-demo
Move 20 files? (y/n) y
Moved 20 files.
Log saved to ~/tidy-demo/.tidy/logs/2026-12-09_17-02-11.json

$ tidy undo ~/tidy-demo
Last run: 2026-12-09_17-02-11 moved 20 files in ~/tidy-demo
Put 20 files back? (y/n) y
Put back 20 files.
Folders Tidy created are left in place; it never deletes anything.
```

Notice `Resume_v2_draft.docx` was **not** flagged: it has different contents, so it's a different version, not a duplicate.

## Commands

| Command | What it does |
|---|---|
| `tidy` | Guided cleanup: pick a folder with the arrow keys, fix anything in the plan, then move |
| `tidy plan [folder]` | Preview only; moves nothing (default folder: `~/Downloads`) |
| `tidy run [folder]` | Moves files after you confirm |
| `tidy undo [folder]` | Reverses the last run; run it again to step back further |
| `tidy rules` | Makes your own rules file at `~/.tidy/rules.yaml` and shows where it is |
| `tidy demo` | Makes a practice folder of fake messy files at `~/tidy-demo` |

**Your rules.** Each rule is a name pattern and a destination; the first match wins. Tidy uses `~/.tidy/rules.yaml` if you have one, otherwise its example rules.

**What Tidy promises**
- **Never deletes.** There is no delete code in Tidy, and a test fails if any is added.
- **Never overwrites.** If a file with the same name is already there, Tidy skips it and tells you.
- **Logs every move** to `.tidy/logs/` inside the folder, saved after each move.
- **Duplicates** (byte-for-byte identical, whatever the name) are moved to `_to_delete/duplicates/`. The cleanest name is kept (`Resume.pdf` beats `Resume (1).pdf`); if tied, the oldest. Both files are re-checked right before the move, and `DUPLICATES-LOG.txt` records what each one is a copy of. [Details](docs/plans/step-4-plan.md)

### What the installer does

[install.sh](install.sh) is short and commented. It:

1. Checks for Python 3.9+ (on a Mac, if it's missing, it tells you how to get Apple's developer tools).
2. Makes a private Python space in `~/.tidy/venv` and installs Tidy there, so nothing touches your system Python.
3. Adds the `tidy` command to `~/.local/bin`. If something else already has that name, it stops instead of replacing it.
4. Adds `~/.local/bin` to your PATH by appending one line to `~/.zshrc`, only if it isn't already there.
5. Asks if you want to try Tidy now.

It never deletes or overwrites anything. To remove Tidy, delete the `~/.tidy` folder and `~/.local/bin/tidy`.

## For developers

```bash
git clone https://github.com/NicoBrand06/tidy.git && cd tidy
python3 -m venv .venv && source .venv/bin/activate
pip install --upgrade pip              # editable installs need a recent pip
pip install -e . -r requirements.txt   # Tidy (as the `tidy` command), PyYAML, pytest
python3 -m pytest                      # builds fake folders; never touches your real files
```

## How it's built

| File | Job |
|---|---|
| `tidy/rules.py` | Reads and checks the rules file |
| `tidy/planner.py` | Decides where each file goes (read-only) |
| `tidy/duplicates.py` | Finds exact copies by SHA-256 fingerprint and picks which to keep |
| `tidy/mover.py` | Moves files safely and writes the log |
| `tidy/undo.py` | Reverses a run from its log |
| `tidy/cli.py` | The command line, guided mode, and messages |
| `tidy/menu.py` | Arrow-key menus in Terminal (falls back to a numbered list) |
| `tidy/demo.py` | Makes the practice folder for `tidy demo` |
| `install.sh` + `pyproject.toml` | The one-line installer and the packaging it uses |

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
