# Tidy

**Cleans up a messy Downloads folder in about a minute, safely. It never deletes a file, and one command undoes everything.**

> Built by Nico, a Cal Poly Industrial Technology student, as a portfolio project in product management and Python. v1 is complete, with 90+ automated tests.

## Try it on a Mac (3 steps)

1. Copy this line. On GitHub, use the copy button that appears on the right of the box:

   ```bash
   curl -fsSL https://raw.githubusercontent.com/NicoBrand06/tidy/main/install.sh | bash
   ```

2. Open Terminal: press **Cmd+Space**, type **Terminal**, press **Return**.
3. Paste with **Cmd+V** and press **Return**. When it asks **Try Tidy now?**, type **y**.

After that, you open Tidy like any other app: press **Cmd+Space**, type **Tidy**, press **Return**. You can also drag it from your Applications folder to the Dock.

Tidy needs Python 3.9 or newer, which most Macs already have. If yours doesn't, the installer tells you how to get it. Pasting the line again updates Tidy.

## The problem

My Downloads folder reached **145 loose files**. There were lecture PDFs, more than 10 versions of my resume, duplicate downloads, and about 1 GB of old installers. I sorted it by hand once, and it filled up again within weeks.

The real cost isn't disk space. It's time and stress. Finding one file means scrolling through everything, and cleaning up feels risky because you might throw away something you still need. Because cleaning up feels risky, people put it off and the mess keeps growing.

**Who it's for:** students, professionals, and anyone whose files end up scattered. They aren't developers, so cleaning up has to be fast and has to feel safe. [Full problem statement](PROBLEM.md)

## How Tidy solves it

Tidy turns cleaning up into something you can review before anything happens.

1. **Pick a folder** with the arrow keys. Nothing to type, nothing to set up.
2. **Tidy suggests a home for every file**, such as School, Career/Resumes, Images, or Spreadsheets. Exact duplicates go to a review folder.
3. **Fix anything that looks wrong**: pick a file, pick its new folder. Nothing has moved yet.
4. **Pick "Looks good".** Every move is written to a log as it happens.
5. **Changed your mind?** Run `tidy undo` and every file goes back where it was.

```text
Which folder should I tidy?  (↑/↓ to move, Enter to choose, q to go back)
 › Downloads
   Desktop
   Documents
   Practice folder (fake files, safe to try)
   Another folder... (type or drag one in)
```

```text
What next?  (↑/↓ to move, Enter to choose, q to go back)
 › Looks good: move 20 files
   Change where a file goes
   Cancel (nothing moves)
```

## What Tidy promises

These rules are built into the code, and tests check them:

- **It never deletes.** There's no delete code in Tidy, and a test fails if anyone adds some. "Cleanup" means moving files to `_to_delete/` for you to review.
- **It never overwrites.** If a file with the same name is already there, Tidy skips it and tells you.
- **Every move is logged** as it happens, so `tidy undo` can reverse a run even if it was interrupted.
- **Duplicates are exact copies only.** Tidy compares file contents, not names. `Resume_v2.docx` isn't a duplicate of `Resume.docx` unless every byte matches. The copy with the cleanest name stays where it is.

## Key product decisions

| Decision | Why |
|---|---|
| Preview first, and ask before moving | People won't trust a tool that moves their files without showing them first. |
| Never delete; review in `_to_delete/` | Losing one important file costs more than the clutter Tidy saves. |
| Suggest, then let people correct | Sorting rules will always guess wrong sometimes. A quick fix keeps people's trust; making them edit a rules file doesn't. |
| Arrow-key menus, no typed paths | Typing a folder path is where non-developers make the most mistakes. |
| One-line install plus a Mac app | Cloning a repo and setting up Python was where most people would give up. |
| Command line before a GUI | It proved the core loop (plan, run, undo) with the least to build. A GUI is on the roadmap. |

Every decision, with the alternatives considered: [docs/decisions.md](docs/decisions.md)

## How I'll know it works

- **No more scrolling:** after a weekly run, about 20 loose files or fewer are left.
- **Nothing lost:** every run ends with the same number of files, just in new places.
- **Undo always works:** `tidy undo` restores every file, every time. Tests check this on generated fake folders.
- **Easy to start:** a new user gets from the GitHub page to their first preview in under 2 minutes.

## Scope

| Shipped (v1) | Next |
|---|---|
| Guided mode with arrow-key menus | Remember corrections for next time |
| Built-in sorting with no setup, plus custom rules | Watch mode: file new downloads automatically |
| Preview, confirm, move; never overwrite | Scheduled weekly runs |
| Move log and `tidy undo` | Stats ("you cleared 120 files") |
| Duplicate detection by file contents | Simple GUI |
| One-line installer and a clickable Mac app | |

## How it was built

I built Tidy in small steps. Each step was planned, tested, and committed before the next one started: [roadmap](docs/roadmap.md), [step plans](docs/plans/). Tests always run on generated fake folders and never touch real files.

<details>
<summary>Command reference and a full example run</summary>

| Command | What it does |
|---|---|
| `tidy` | Guided cleanup: pick a folder with the arrow keys, fix anything in the plan, then move |
| `tidy plan [folder]` | Preview only; moves nothing (default folder: `~/Downloads`) |
| `tidy run [folder]` | Moves files after you confirm |
| `tidy undo [folder]` | Reverses the last run; run it again to step back further |
| `tidy rules` | Makes your own rules file at `~/.tidy/rules.yaml` and shows where it is |
| `tidy demo` | Makes a practice folder of fake messy files at `~/tidy-demo` |


**Your own rules.** Each rule is a name pattern and a destination folder, and the first rule that matches wins. Tidy uses `~/.tidy/rules.yaml` if you have one, and otherwise its [built-in rules](tidy/example-rules.yaml).

A real run on the practice folder (20 messy files, including exact duplicates):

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

</details>

<details>
<summary>What the installer does</summary>

[install.sh](install.sh) is short and commented. It:

1. Checks for Python 3.9 or newer. On a Mac where it's missing, it tells you how to get Apple's developer tools.
2. Makes a private Python environment in `~/.tidy/venv` and installs Tidy into it, so nothing touches your system Python.
3. Adds the `tidy` command to `~/.local/bin`. If something else already has that name, it stops instead of replacing it.
4. Adds `~/.local/bin` to your PATH by appending one line to `~/.zshrc`, and only if that line isn't there already.
5. On a Mac, makes the Tidy app in `~/Applications`. It's built on your own Mac rather than downloaded, so macOS doesn't block it as "from an unidentified developer".
6. Asks if you want to try Tidy now.

It never deletes or overwrites anything. To remove Tidy, delete `~/.tidy`, `~/.local/bin/tidy`, and `~/Applications/Tidy.app`.
</details>

<details>
<summary>For developers</summary>

```bash
git clone https://github.com/NicoBrand06/tidy.git && cd tidy
python3 -m venv .venv && source .venv/bin/activate
pip install --upgrade pip              # editable installs need a recent pip
pip install -e . -r requirements.txt   # Tidy (as the `tidy` command), PyYAML, pytest
python3 -m pytest                      # builds fake folders; never touches your real files
```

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
| `install.sh` + `pyproject.toml` | The one-line installer (and Mac app) and the packaging it uses |

</details>
