# Step 5 plan: polish

**Goal:** someone who finds Tidy on GitHub can try it safely in two minutes, and when something goes wrong, the message says what happened and how to fix it.

## Clear errors (`tidy/cli.py`, `tidy/rules.py`)

| Situation | Message tells you |
|---|---|
| Folder doesn't exist | It can't find it, plus the tip to drag the folder into Terminal |
| macOS blocks access (common for Downloads) | Where in System Settings to allow Terminal |
| PyYAML not installed (new Terminal window, venv off) | Run `source .venv/bin/activate` |
| No rules file found | Run Tidy from its project folder, or pass `--rules` |
| Empty or broken rules file | Which file, which rule, what's wrong |
| Ctrl+C at the y/n question | "Cancelled. Nothing was moved." |
| Ctrl+C during a run | Everything moved so far is logged, so `tidy undo` can put it back |

## Safe demo (`demo/make_demo_folder.py`)
Creates a realistic messy folder (lecture PDFs, resume versions, duplicates, installers, screenshots) at `~/tidy-demo`. It refuses to touch a folder that already has files in it.

## README
A real transcript of plan → run → undo on the demo folder, so readers see Tidy working without running it.

## Done when
Tests cover each error message, the demo script, and the "refuses a non-empty folder" rule. Every earlier test still passes.
