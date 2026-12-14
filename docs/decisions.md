# Decisions log

Short records of the choices behind Tidy, so the reasoning stays visible. Newest at the bottom.

## 2026-12-08: Never delete files
**Decision:** Tidy never deletes. "Cleanup" means moving files into a `_to_delete/` folder that the user empties themselves.
**Why:** Fear of losing something is the main reason people avoid cleaning up. A tool that can't delete removes that fear and makes every action reversible.

## 2026-12-08: Dry run comes first
**Decision:** The first working version only previews. Moving files will require an explicit flag.
**Why:** Users build trust by seeing the plan before anything changes. It also lets us test the sorting logic with zero risk.

## 2026-12-08: Rules file instead of fixed categories (supersedes "sort by file type")
**Decision:** v1 reads a YAML rules file that maps file-name patterns to folders; first match wins, and unmatched files go to `Misc/`. The first preview script sorted by file type only, to prove the basic loop.
**Why:** File type alone can't tell a lecture PDF from a resume PDF. Name-based rules match how people actually think about their files (by class, job search, project).

## 2026-12-08: Standard library first; PyYAML allowed
**Decision:** Standard library for everything except reading the rules file, which may use PyYAML.
**Why:** Fewer installs means an easier start. YAML is far friendlier to hand-edit than JSON, which earns PyYAML its place.

## 2026-12-08: Top level only, skip hidden files and folders
**Decision:** Tidy looks only at files directly in the chosen folder. It skips subfolders and hidden files like `.DS_Store`.
**Why:** Subfolders are usually already organized by the user, and hidden files belong to the system. Keeps v1 predictable.

## 2026-12-09: Duplicates are flagged, never deleted
**Decision:** Tidy detects duplicates by file contents (hash). The cleanest-named copy stays; extra copies move to `_to_delete/duplicates/` for the user to review.
**Why:** Same "never delete" promise. The user decides, Tidy just points them out.

## 2026-12-09: Personal rules stay off GitHub
**Decision:** The repo ships a generic `example-rules.yaml`. Personal rules (`rules.yaml`, `starting-rules.yaml`) and the original prototype are git-ignored.
**Why:** They contain real file names. The example gives the same effect for anyone trying Tidy.

## 2026-12-09: Split the code into a small package
**Decision:** `tidy/` holds `rules.py` (read and check rules), `planner.py` (decide where files go) and `cli.py` (the command line). Run it with `python3 -m tidy`.
**Why:** Each file has one job, so each can be tested on its own, and `run` and `undo` can reuse the same planner. Making `tidy` an installed command is saved for polish.

## 2026-12-09: Planning is read-only and tested on fake folders
**Decision:** `plan` only reads the folder. Tests build a fake Downloads in a temp directory and check the folder is unchanged afterward.
**Why:** The preview is the user's safety check, so it must be impossible for it to change anything. Testing on real files would risk the very thing Tidy promises to protect.

## 2026-12-09: `run` asks before moving, and logs from day one
**Decision:** `tidy run` shows the plan and asks "Move N files? (y/n)"; `--yes` skips the question. The JSON log ships with `run` (not later with undo) and is saved after every single move, in a hidden `.tidy/logs/` folder inside the tidied folder.
**Why:** One last look prevents surprises. Logging every move is a hard rule, and saving after each move means even a crash leaves an accurate record for undo.

## 2026-12-09: Destinations must stay inside the folder
**Decision:** Rules can't send files to `../` or an absolute path like `/Users/...`.
**Why:** A typo in a rules file should never scatter files around the computer.

## 2026-12-09: Undo works like a stack and keeps the log
**Decision:** `tidy undo` reverses the newest run that hasn't been undone; running it again steps back one more run. The log is never removed; undo adds an `undone` section recording what it restored and skipped.
**Why:** It behaves like Undo in any app, so there's nothing new to learn. Keeping the log means there's always a full history of what happened.

## 2026-12-09: Undo leaves created folders in place
**Decision:** After undo, the folders `run` created (like `School/`) stay, even if empty.
**Why:** Tidy never deletes anything, folders included. Empty folders are harmless and easy to remove by hand.

## 2026-12-09: Duplicates by exact contents, with layered failsafes
**Decision:** Two files are duplicates only if their SHA-256 fingerprints match (identical bytes). The cleanest name is kept, then the oldest. Extra copies are moved to `_to_delete/duplicates/`, never deleted. Failsafes: re-fingerprint both files right before moving, skip if anything changed or the kept copy is gone; log `duplicate_of` so undo works; a plain-English `DUPLICATES-LOG.txt` and a `_to_delete/README.txt`; and a test that fails if any delete call ever appears in Tidy's code.
**Why:** Matching by name would flag different versions of a resume as "the same". A duplicate is the one case where Tidy suggests something is unneeded, so it gets extra checks and a human-readable paper trail. (Nico asked for a 100% failsafe; no code path can delete a file.)

## 2026-12-09: Files that vanish between plan and run are skipped
**Decision:** If a planned file is gone when `run` reaches it, it's skipped and reported instead of crashing.
**Why:** Found while testing the duplicate failsafes. Users can move files while Tidy is waiting at the y/n question.

## 2026-12-09: Errors explain the fix, not just the problem
**Decision:** Common failures (missing folder, macOS privacy block, PyYAML not installed, no rules file, Ctrl+C) each print a plain-English message with the next step, instead of a Python traceback.
**Why:** The target user isn't a developer. A traceback reads as "it broke"; a message with the fix keeps their trust.

## 2026-12-09: A demo folder instead of trying it on real files
**Decision:** A demo script (now `tidy demo`) creates a realistic messy folder, and refuses any folder that already has files.
**Why:** People (and interviewers) can see every feature in two minutes with zero risk to their own files.

## 2026-12-11: One-line install and a guided mode
**Decision:** `install.sh` is run with `curl ... | bash`. It installs Tidy into its own private Python space (`~/.tidy/venv`) from a GitHub download, links a `tidy` command into `~/.local/bin`, and appends that folder to PATH. Typing `tidy` on its own asks questions (which folder, then y/n) instead of needing commands. The example rules and demo moved inside the package so they come with every install; personal rules live in `~/.tidy/rules.yaml`.
**Why:** The person with a messy Downloads folder isn't a developer. Cloning, `cd`, and virtual environments were the biggest drop-off point. Alternatives: Homebrew (needs a tap and Homebrew itself), `pipx` (most people don't have it), publishing to PyPI (adds a release process). A plain script needs nothing extra and can be read top to bottom. It follows the same safety rules as Tidy: it deletes nothing, never replaces an existing `tidy` command, and only appends to the shell file.

## 2026-12-11: Arrow-key menus and corrections instead of typing
**Decision:** Guided mode lists Downloads, Desktop and Documents (whichever exist), a practice folder, and "another folder", picked with the arrow keys. After the preview you can change where any file goes, or leave it put, before anything moves. The built-in rules now cover videos, audio, spreadsheets, presentations and code, so most files land somewhere sensible with no setup. The menu uses only the standard library (`termios`), with a numbered list as a fallback.
**Why:** Nico's feedback: people shouldn't have to type folder paths or understand rules files. Typing a path is the most error-prone step for a non-developer, and a wrong guess by Tidy should be a quick fix, not a reason to edit YAML. Alternatives: a menu library such as `questionary` (an extra dependency for one feature) or `curses` (takes over the whole screen and hides the plan). Corrections apply to one run for now; remembering them is on the roadmap.

## 2026-12-13: A page in the browser, opened by a Tidy app the installer builds
**Decision:** `tidy web` runs a small server on the Mac (127.0.0.1 only, secret token on every request, Host header checked) and opens a page with folder buttons, a duplicates setting, the plan with a menu per file, **Tidy up**, and **Undo**. On a Mac, `install.sh` builds `~/Applications/Tidy.app`, which runs `tidy web`. Installing still takes one pasted line in Terminal; after that, nobody needs Terminal.
**Why:** Nico wants Tidy usable by people who'd never open Terminal ("my mom"). Options considered: (1) a public website: it can't move files on your computer; Chrome's File System Access API comes closest but is Chrome-only, would mean rewriting Tidy in JavaScript, and Chrome blocks some sensitive folders; (2) a downloadable app or `.command` file: since macOS 15 (Sequoia), unsigned downloads only open via System Settings > Privacy & Security > Open Anyway, and signing needs a paid Apple Developer account; (3) a local page (chosen): reuses all the tested Python and its never-delete rules, works in any browser. An app built on the Mac by the installer isn't marked as downloaded, so it opens normally. The page only moves files the person saw in the preview; anything that arrives later stays put.

## 2026-12-14: The Tidy app starts Tidy through Terminal, so macOS asks for permission
**Decision:** Tidy.app opens a small Terminal window that runs `tidy web`, instead of running it invisibly in the background. If macOS still blocks a folder, the page shows three steps and an **Open Privacy Settings** button that jumps straight to Files & Folders. Re-running the installer updates a Tidy.app it made before (it checks for Tidy's own ID inside), and still leaves anyone else's app alone.
**Why:** Nico's first Mac test: picking Downloads failed with no "Allow" prompt. macOS protects Downloads, Desktop and Documents, and only asks permission for apps that can show a window; a background app made by a script is refused silently. Terminal is a real app, so macOS asks "Terminal would like to access files in your Downloads folder" and remembers the answer. The trade-off is a small Terminal window while Tidy runs. Removing it would take a properly signed Mac app (paid Apple Developer account), which stays on the roadmap.
