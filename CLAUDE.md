# Tidy — project context

## Who I am
I'm Nico, a Cal Poly Industrial Technology student aiming for product management. I'm still learning to code.
This is a portfolio project, so clean code AND a clear product story (README, problem statement, scope) both matter.

## The product
Tidy is a Python command-line tool that organizes messy folders (mainly ~/Downloads) using a rules file.

Problem it solves: my Downloads hit ~145 loose files (lecture PDFs, 10+ resume versions, duplicate
downloads, ~1 GB of old installers). It was organized once by hand, but it refills every few weeks.

v1 scope:
- Rules file (YAML) mapping filename regex/extensions → destination folders (see starting-rules.yaml)
- `tidy plan <folder>`: dry-run preview grouped by destination
- `tidy run <folder>`: performs the moves, never overwrites, writes a JSON move log
- `tidy undo`: reverses the last run from the log
- Duplicate detection by file hash → _to_delete/duplicates (keep the cleanest-named original)
- Unmatched files → Misc

Later (not v1): watch mode that auto-files new downloads, scheduled runs, stats, simple GUI.

## How to work with me
- Explain decisions briefly in plain language. When I ask "explain this", teach it — I need to be able to explain this project in interviews.
- Build in small steps. Each step must run and be verified before moving on.
- Use plan mode / write a plan before any multi-file change.
- Write tests (pytest) alongside features. Use a generated fake test folder — NEVER test on my real Downloads.
- Commit after each working step with a clear message.
- Standard library first; only add a package if clearly worth it (PyYAML is fine).

## Hard rules
- Never write code that deletes files. "Cleanup" = move to _to_delete/.
- Never overwrite an existing file; skip and report instead.
- Every move must be logged so it can be undone.

## My setup
MacBook Air (Apple Silicon), Python 3, GitHub Desktop.
