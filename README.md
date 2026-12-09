# Tidy

**A safe command-line tool that organizes messy folders like Downloads, using simple rules, without ever deleting a file.**

> Status: all v1 features work today: `plan`, `run`, `undo`, and duplicate detection. Polish is next.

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

## Try it today

Requires Python 3 (already on most Macs). One-time setup in Terminal, from the project folder:

```bash
python3 -m venv .venv               # a private Python space just for Tidy
source .venv/bin/activate           # turn it on (do this each new Terminal window)
pip install -r requirements.txt     # installs PyYAML and pytest
```

Then preview a folder:

```bash
python3 -m tidy plan                # preview ~/Downloads
python3 -m tidy plan ~/Desktop      # preview any other folder
python3 -m tidy plan --rules my.yaml
```

When the preview looks right, move the files:

```bash
python3 -m tidy run                 # shows the plan, then asks "Move N files? (y/n)"
```

`run` never overwrites (it skips and tells you) and logs every move to `.tidy/logs/` inside the folder.

**Duplicates:** files with exactly the same contents (whatever their names) are found automatically. The copy with the cleanest name is kept (`Resume.pdf` beats `Resume (1).pdf`; if tied, the oldest wins). Extra copies are moved, never deleted, to `_to_delete/duplicates/`, where `DUPLICATES-LOG.txt` says what each one is a copy of. Before each move Tidy re-checks that both files are still identical. Details: [docs/plans/step-4-plan.md](docs/plans/step-4-plan.md).

Changed your mind? Put everything back:

```bash
python3 -m tidy undo                # reverses the last run; run it again to step back further
```

Tidy uses `rules.yaml` if you have one, otherwise [example-rules.yaml](example-rules.yaml). `plan` only prints a preview; it never moves or deletes anything.

Run the tests (they use a fake folder, never your real files):

```bash
python3 -m pytest
```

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
