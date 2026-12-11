# Step 6 plan: one-command install

**Goal:** someone who finds Tidy on GitHub copies one line into Terminal, and Tidy installs itself and walks them through their first cleanup by asking questions. No `cd`, no virtual environments, no Git.

```bash
curl -fsSL https://raw.githubusercontent.com/NicoBrand06/tidy/main/install.sh | bash
```

## What the installer (`install.sh`) does

1. Checks Python 3.9+ is there. If not, says how to get it (on a Mac, the "install developer tools" window) and stops.
2. Makes a private Python space at `~/.tidy/venv` and installs Tidy and PyYAML into it, straight from GitHub. Nothing touches the system Python.
3. Puts a `tidy` command in `~/.local/bin`. If something else is already called `tidy` there, it stops instead of replacing it.
4. Adds `~/.local/bin` to your PATH in your shell's startup file (`~/.zshrc` on a Mac), only if it isn't already there. It only appends; it never rewrites the file.
5. Asks "Try Tidy now? (y/n)" and, if yes, starts the guided mode.

Running the same line again updates Tidy. Your rules file and logs are left alone.

## Guided mode (`tidy` with nothing after it)

1. Says what Tidy does and promises (never deletes, undo anytime).
2. Asks which folder: Enter for Downloads, or drag a folder from Finder. Handles the quotes and backslashes that drag-and-drop adds.
3. Shows the preview, asks "Move N files? (y/n)".
4. Ends with how to undo and where the rules file is.

## Where rules come from now

`--rules FILE`, then `rules.yaml` in the current folder (for development), then your personal `~/.tidy/rules.yaml`, then the built-in example that ships inside the package. `tidy rules` makes your personal copy (never overwriting one that exists) and prints where it is.

## Packaging

A `pyproject.toml` so `pip` can install Tidy and create the `tidy` command. The example rules move into `tidy/` so they ship with it. `python3 -m tidy` still works for development.

## Safety

- The installer deletes nothing and overwrites nothing of the user's.
- The guided mode uses the exact same plan/run code, with the same y/n confirmation and log.

## Done when

Tests cover guided mode (Enter for Downloads, dragged paths, cancel), the rules lookup order, and `tidy rules` not overwriting. The installer runs end to end in a throwaway home folder on Linux and on a Mac with Python 3.9. Every earlier test still passes.
