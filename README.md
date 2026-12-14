# Tidy

**Tidy sorts a messy folder, like Downloads, into sensible subfolders. It shows you the plan first, never deletes a file, and undoes everything with one click.**

> A product management portfolio project by Nico, a Cal Poly Industrial Technology student. This README is written like a product brief: problem, users, goals, decisions and trade-offs, scope, and how success will be measured. The code is Python, and 100+ automated tests back the safety rules.

<p align="center">
<img src="docs/images/web-pick.png" width="32%" alt="Tidy's first screen: colored folder buttons for Downloads, Desktop, Documents and a practice folder, and a Show me the plan button">
<img src="docs/images/web-plan.png" width="32%" alt="Tidy's plan: each destination drawn as a colored folder holding its files, each file with a menu to change where it goes, and a Tidy up button">
<img src="docs/images/web-done.png" width="32%" alt="After tidying: a check mark, All tidy, a count of files per folder, and an Undo button">
</p>

## Try it on a Mac

1. Copy this line. On GitHub, the copy button is at the right of the box.

   ```bash
   curl -fsSL https://raw.githubusercontent.com/NicoBrand06/tidy/main/install.sh | bash
   ```

2. Open Terminal: press **Cmd+Space**, type **Terminal**, and press **Return**.
3. Paste with **Cmd+V** and press **Return**. When it asks **Open Tidy now?**, type **y**.

That's the only time you type anything into Terminal. From then on, open the **Tidy** app (Cmd+Space, then "Tidy"). It opens in your web browser. The first time you pick a folder, your Mac asks whether Terminal can access it: click **Allow**. You need Python 3.9 or newer, which most Macs already have.

---

## 1. The problem

Downloads folders fill up faster than anyone cleans them. Mine reached **145 loose files**: lecture PDFs, more than 10 versions of my resume, duplicate downloads, and about 1 GB of old installers. I sorted it by hand once, and it was full again within weeks.

Disk space isn't the real cost. Time and risk are. Finding one file means scrolling through everything. Cleaning up feels risky because you might throw away something you still need. So people put it off, and the mess keeps growing.

**Problem statement:** people with cluttered folders avoid cleaning them up because doing it by hand is slow and feels unsafe. They need a way to organize a folder that's fast, that they can review before anything changes, and that they can always reverse. [Full problem statement](PROBLEM.md)

## 2. Who it's for

| User | What they need | What gets in their way |
|---|---|---|
| **Students** (me) | Lecture files, assignments and resumes in predictable places | Hundreds of downloads a semester, with no time to file them |
| **Professionals** | Invoices, contracts and drafts they can find quickly | Many versions of the same file, so they're afraid to delete anything |
| **Non-technical family members** (think: my mom) | A cleanup that "just works" with buttons | They won't use a command line, edit a settings file, or type a folder path |

> These users are working assumptions, based on my own folder and the people I know. Validating them is the next step (see [section 8](#8-open-questions-and-what-id-validate-next)).

## 3. Goals and non-goals

**Goals**
- Get a messy folder down to a handful of loose files in one sitting.
- Make the cleanup **feel safe**: show a preview, ask before moving, allow undo, and never delete.
- Work for someone who has never opened Terminal.

**Non-goals (on purpose)**
- **Deleting files.** Tidy moves things to `_to_delete/` for a person to review. It never deletes anything itself.
- **Cloud drives, email attachments, or sorting inside subfolders.** v1 only sorts the loose files at the top of a folder.
- **AI that guesses what a file is.** Plain rules are predictable and easy to explain, and corrections take one click.

## 4. How success will be measured

These targets were set before building. **Results are still to be gathered.** I won't fill these in until real people have used Tidy.

| Metric | Target | How it's measured | Result |
|---|---|---|---|
| Loose files left after a run | 20 or fewer (from ~145) | Count of top-level files before and after | _To measure_ |
| Files lost, deleted or overwritten | 0, always | Built into the code; tests compare file counts before and after every run | Passing in tests; _real-world: to measure_ |
| Undo restores everything | 100% of runs | Tests run → undo → compare; real users' undo logs | Passing in tests; _real-world: to measure_ |
| Time from GitHub page to first preview | Under 2 minutes | Timed sessions with first-time users | _To measure_ |
| A non-technical user finishes a cleanup without help | 3 out of 3 test users | Watch 3 people who don't code try it, without helping them | _To measure_ |
| Plan suggestions they accept unchanged | 80% or more of files | Count the corrections per run | _To measure_ |

## 5. The solution

Tidy turns cleanup into something you can **review before it happens**.

1. **Pick a folder**: Downloads, Desktop, Documents, or a practice folder of fake files.
2. **See the plan.** Every file gets a suggested home, such as School, Career/Resumes, Images or Spreadsheets. Exact duplicates are set aside for review.
3. **Fix anything wrong** with the menu next to each file, or choose "Leave it where it is". Nothing has moved yet.
4. **Press Tidy up.** Every move is logged as it happens.
5. **Changed your mind?** Press **Undo**.

**Promises the code enforces (and tests check):**
- **It never deletes.** There's no delete code in Tidy, and a test fails if anyone adds some.
- **It never overwrites.** If a file with that name already exists, Tidy skips it and says so.
- **Every move is logged.** Undo works even if a run was interrupted.
- **Duplicates are flagged, not removed.** Only byte-for-byte identical files count as duplicates. `Resume_v2.docx` isn't a duplicate of `Resume.docx`. The copy with the cleanest name stays where it is.

## 6. Key decisions and trade-offs

| Decision | Alternative I didn't pick | Why | Trade-off I accepted |
|---|---|---|---|
| **Never delete. "Cleanup" means moving files to `_to_delete/`** | Delete obvious junk, like old installers | Losing one important file costs more than any clutter Tidy saves. Trust is the product. | The user still empties `_to_delete/` themselves |
| **Flag duplicates; don't remove them** | Keep one copy and delete the rest | A wrongly flagged "duplicate" could be the only copy of something | Duplicates take an extra review step |
| **Exact-content matching for duplicates** | Match by similar names, like "Resume (1)" | Name matching would flag different resume versions as copies | Near-duplicates (an edited copy) aren't caught |
| **Preview, then confirm** | Sort automatically | People won't trust a tool that moves their files without showing them first | One extra click per run |
| **Rules, not AI** | Use a model to guess categories | Rules are predictable, explainable, offline and free | Some guesses are wrong, so one-click corrections are needed |
| **Built the command line first, then pivoted to a browser page** | Build a GUI from day one | The command line proved the core loop (plan, run, undo) with the least work. Then I realized the people with the messiest folders won't use Terminal. | Rebuilt the front end, though all the core code stayed |
| **The page runs locally, not as a public website** | A website, which would need no install | A website can't move files on your computer. The browser-only option worked in Chrome alone and meant rewriting everything. | One-time install by pasting a line into Terminal |
| **No paid Apple signing ($99/yr)** | A signed, notarized Mac app | Not worth paying for before users are validated | A small Terminal window stays open while Tidy runs, because that's what lets macOS ask for folder permission |
| **Standard library first (one dependency, PyYAML)** | Frameworks for the UI or the server | Less to install, less to break, and easier to explain | More hand-written code |

All 20+ decisions, with dates and alternatives: [docs/decisions.md](docs/decisions.md)

## 7. Scope

| v1: shipped | v2: next | Not planned |
|---|---|---|
| Browser page with buttons, plus arrow-key menus in Terminal | Remember corrections, so the same kind of file goes to the same place next time | Deleting files |
| Built-in sorting with no setup, and optional custom rules | Watch mode that files new downloads automatically | Cloud drives |
| Preview, then confirm before anything moves | Scheduled weekly runs | Sorting inside subfolders |
| Never overwrites; skips and reports instead | Stats ("you cleared 120 files") | |
| Move log and one-click Undo | A signed Mac app with no Terminal window | |
| Duplicate detection by file contents | Windows support | |
| One-line installer and a clickable Mac app | | |

## 8. Open questions and what I'd validate next

- [ ] **Do non-technical users finish without help?** Watch 3 people who don't code use Tidy on a practice folder. _Findings:_
- [ ] **Are the built-in folders the right ones?** Count corrections per run. Which files get moved most? _Findings:_
- [ ] **Does the Terminal window confuse people?** Ask after each session. _Findings:_
- [ ] **Do people come back?** Is Tidy used again a week later without a reminder? _Findings:_
- [ ] **Would people pay for a signed app** with no Terminal step? _Findings:_

## 9. How it was built

Tidy was built in 9 small steps. Each one was planned, tested, and committed before the next started. Two pivots came from testing:
1. **Commands → guided Terminal menus.** I wanted it to be copy, paste, and answer a few questions, with no paths or flags to type.
2. **Terminal → browser page**, for users like my mom. Then my first real Mac test found that macOS was silently blocking access to Downloads, which led to the Terminal-window launcher.

For the step-by-step history, see the [roadmap](docs/roadmap.md), the [step plans](docs/plans/) and the [decision log](docs/decisions.md). Tests always run on generated fake folders and never touch real files.

## Under the hood

<details>
<summary>Command reference and a full example run (for Terminal users)</summary>

| Command | What it does |
|---|---|
| `tidy web` | Opens Tidy in your browser (this is what the Tidy app runs) |
| `tidy` | Guided cleanup in Terminal: pick a folder with the arrow keys, fix anything in the plan, then move |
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
5. On a Mac, makes the Tidy app in `~/Applications` (or updates the one it made before). Clicking it opens a small Terminal window that runs Tidy and opens the page in your browser. Going through Terminal is what makes macOS ask "Allow access to Downloads?"; a background app gets refused without being asked. It's built on your own Mac rather than downloaded, so macOS doesn't block it as "from an unidentified developer".
6. Asks if you want to open Tidy now.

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
| `tidy/web.py` + `tidy/web.html` | The browser page and the small local server behind it |
| `tidy/demo.py` | Makes the practice folder for `tidy demo` |
| `install.sh` + `pyproject.toml` | The one-line installer (and Mac app) and the packaging it uses |

</details>
