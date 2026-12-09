"""The command line: `python3 -m tidy plan|run|undo <folder>`."""

import argparse
import sys
from pathlib import Path

from tidy.mover import run_plan
from tidy.planner import Plan, build_plan
from tidy.rules import RulesError, find_rules_file, load_rules
from tidy.undo import UndoError, find_last_run, read_log, undo_run


def plural(count: int, word: str) -> str:
    """plural(1, 'file') -> '1 file'; plural(3, 'file') -> '3 files'."""
    return f"{count} {word}" if count == 1 else f"{count} {word}s"


def format_plan(folder: Path, plan: Plan, fallback: str, preview: bool = True) -> str:
    """Turn a plan into text that's easy to skim."""
    note = "Nothing will be moved. This is only a preview." if preview else "Here's what will move:"
    lines = [f"Tidy plan for: {folder}", note, ""]
    total = plan.total()
    if total == 0:
        lines.append("No files to organize here.")
        return "\n".join(lines)

    # Alphabetical, but the fallback folder (unmatched files) goes last.
    for dest in sorted(plan, key=lambda d: (d == fallback, d.lower())):
        files = plan[dest]
        lines.append(f"{dest}/  ({plural(len(files), 'file')})")
        for file in files:
            if file in plan.duplicates:
                lines.append(f"    {file.name}  (exact copy of {plan.duplicates[file].name})")
            else:
                lines.append(f"    {file.name}")
        lines.append("")

    lines.append(f"Total: {plural(total, 'file')} would go into {plural(len(plan), 'folder')}.")
    if plan.duplicates:
        lines.append(f"{plural(len(plan.duplicates), 'duplicate')} would be moved (never deleted) "
                     "to _to_delete/duplicates/ for you to review.")
    return "\n".join(lines)


def format_result(result) -> str:
    """Summarize a run: what moved, what was skipped, and where the log is."""
    lines = [f"Moved {plural(len(result.moved), 'file')}."]
    if result.skipped:
        lines.append(f"Skipped {plural(len(result.skipped), 'file')} (nothing was overwritten):")
        lines.extend(f"    {item['file']}: {item['reason']}" for item in result.skipped)
    lines.append(f"Log saved to {result.log_path}")
    return "\n".join(lines)


def confirm(ask, question: str) -> bool:
    """Ask a y/n question. Only 'y' or 'yes' counts as yes; Ctrl+C or Ctrl+D counts as no."""
    try:
        return ask(question).strip().lower() in ("y", "yes")
    except (KeyboardInterrupt, EOFError):
        print()
        return False


def undo_command(folder: Path, yes: bool, ask) -> int:
    """Handle `tidy undo`: reverse the newest run that hasn't been undone."""
    try:
        log_path = find_last_run(folder)
        if log_path is None:
            print(f"Nothing to undo in {folder}.")
            return 0
        count = len(read_log(log_path).get("moved", []))
    except UndoError as error:
        print(f"tidy: {error}", file=sys.stderr)
        return 2

    print(f"Last run: {log_path.stem} moved {plural(count, 'file')} in {folder}")
    if not yes and not confirm(ask, f"Put {plural(count, 'file')} back? (y/n) "):
        print("Cancelled. Nothing was moved.")
        return 1

    result = undo_run(folder, log_path)
    print(f"\nPut back {plural(len(result.restored), 'file')}.")
    if result.skipped:
        print(f"Skipped {plural(len(result.skipped), 'file')} (nothing was overwritten):")
        for item in result.skipped:
            print(f"    {item['file']}: {item['reason']}")
    print("Folders Tidy created are left in place; it never deletes anything.")
    return 0


def main(argv=None, ask=input) -> int:
    """Run Tidy, turning common problems into plain-English messages."""
    try:
        return _main(argv, ask)
    except PermissionError as error:
        print(
            f"tidy: macOS didn't allow access to {error.filename}.\n"
            "Open System Settings > Privacy & Security > Files and Folders,\n"
            "find Terminal, and turn on the folder you want to tidy. Then try again.",
            file=sys.stderr,
        )
        return 2
    except KeyboardInterrupt:
        print(
            "\nStopped. Every file moved so far is in the log, "
            "so `python3 -m tidy undo` can put it back.",
            file=sys.stderr,
        )
        return 130


def _main(argv, ask) -> int:
    parser = argparse.ArgumentParser(prog="tidy", description="Organize messy folders with rules.")
    commands = parser.add_subparsers(dest="command", required=True)

    plan_cmd = commands.add_parser("plan", help="preview where files would go (moves nothing)")
    run_cmd = commands.add_parser("run", help="move files into their folders (asks first)")
    for cmd in (plan_cmd, run_cmd):
        cmd.add_argument("folder", nargs="?", default="~/Downloads",
                         help="folder to organize (default: ~/Downloads)")
        cmd.add_argument("--rules", help="rules file (default: rules.yaml, else example-rules.yaml)")
    run_cmd.add_argument("--yes", action="store_true", help="don't ask for confirmation")
    undo_cmd = commands.add_parser("undo", help="put back the files from the last run (asks first)")
    undo_cmd.add_argument("folder", nargs="?", default="~/Downloads",
                          help="folder to undo in (default: ~/Downloads)")
    undo_cmd.add_argument("--yes", action="store_true", help="don't ask for confirmation")

    args = parser.parse_args(argv)

    folder = Path(args.folder).expanduser().resolve()
    if not folder.is_dir():
        print(
            f"tidy: can't find the folder {folder}\n"
            "Check the spelling. Tip: type the command, then drag the folder from Finder "
            "into Terminal to paste its exact path.",
            file=sys.stderr,
        )
        return 2

    if args.command == "undo":
        return undo_command(folder, args.yes, ask)

    try:
        rules_path = find_rules_file(args.rules, Path.cwd())
        rules = load_rules(rules_path)
    except RulesError as error:
        print(f"tidy: {error}", file=sys.stderr)
        return 2

    if rules_path.name == "example-rules.yaml":
        print("Using example-rules.yaml. Copy it to rules.yaml to make your own.\n")

    plan = build_plan(folder, rules)
    print(format_plan(folder, plan, rules.fallback, preview=args.command == "plan"))

    if args.command == "plan":
        return 0

    # `run` from here on.
    total = plan.total()
    if total == 0:
        return 0
    if not args.yes and not confirm(ask, f"\nMove {plural(total, 'file')}? (y/n) "):
        print("Cancelled. Nothing was moved.")
        return 1

    print()
    print(format_result(run_plan(folder, plan)))
    return 0
