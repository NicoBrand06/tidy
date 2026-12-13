# Step 7 plan: pick with arrow keys, fix the plan before it runs

**Goal:** nobody has to type a folder path or know what a rules file is. Tidy suggests where everything goes, you pick and correct with the arrow keys, and only then does it move anything.

## 1. Pick a folder with the arrow keys (`tidy/menu.py`)

```
Which folder should I tidy?  (↑/↓ to move, Enter to choose)
 › Downloads
   Desktop
   Documents
   Practice folder (fake files, safe to try)
   Another folder... (type or drag one in)
```

- Only folders that exist are listed.
- Standard library only: `termios`/`tty` read the arrow keys. Long lists scroll.
- If arrow keys aren't possible (not a real Terminal, or Windows), it falls back to a numbered list: type 1, 2, 3...
- `q` or Esc backs out. Ctrl+C cancels and nothing moves.

## 2. Smarter built-in sorting (`tidy/example-rules.yaml`)

With no setup, files go to sensible folders: School, Career/Resumes, Personal/Finance, Images, Videos, Audio, Documents, Spreadsheets, Presentations, Code, Archives, installers to `_to_delete/installers`. Anything unknown goes to Misc. People with their own `~/.tidy/rules.yaml` keep it.

## 3. Correct the plan before moving

After the preview:

```
What next?
 › Looks good: move 20 files
   Change where a file goes
   Cancel (nothing moves)
```

"Change where a file goes": pick the file from a list, then pick its new home (one of the planned folders, a new folder you name, or "leave it where it is"). The updated plan is shown again, and you can keep correcting until it's right. Corrections apply to this run only (remembering them is a later step).

Moving a duplicate somewhere else turns it back into a regular file for this run. A typed folder name gets the same checks as a rule (no `..`, not absolute).

## Safety

Unchanged: preview first, explicit confirm, never delete, never overwrite, every move logged, `tidy undo` works. `tidy plan/run/undo` keep working exactly as before for people who prefer commands.

## Done when

Tests cover the menu's key handling (up, down, wrap, scroll, Enter, q), the numbered fallback, folder list, each correction, and the full guided flow with fake key presses. Every earlier test still passes on Python 3.9.
