"""The command line: `python3 -m tidy plan|run <folder> [--rules FILE]`."""

import argparse
import sys
from pathlib import Path

from tidy.mover import run_plan
from tidy.planner import Plan, build_plan
from tidy.rules import RulesError, find_rules_file, load_rules


def plural(count: int, word: str) -> str:
    """plural(1, 'file') -> '1 file'; plural(3, 'file') -> '3 files'."""
    return f"{count} {word}" if count == 1 else f"{count} {word}s"


def format_plan(folder: Path, plan: Plan, fallback: str, preview: bool = True) -> str:
    """Turn a plan into text that's easy to skim."""
    note = "Nothing will be moved. This is only a preview." if preview else "Here's what will move:"
    lines = [f"Tidy plan for: {folder}", note, ""]
    total = sum(len(files) for files in plan.values())
    if total == 0:
        lines.append("No files to organize here.")
        return "\n".join(lines)

    # Alphabetical, but the fallback folder (unmatched files) goes last.
    for dest in sorted(plan, key=lambda d: (d == fallback, d.lower())):
        files = plan[dest]
        lines.append(f"{dest}/  ({plural(len(files), 'file')})")
        lines.extend(f"    {file.name}" for file in files)
        lines.append("")

    lines.append(f"Total: {plural(total, 'file')} would go into {plural(len(plan), 'folder')}.")
    return "\n".join(lines)


def format_result(result) -> str:
    """Summarize a run: what moved, what was skipped, and where the log is."""
    lines = [f"Moved {plural(len(result.moved), 'file')}."]
    if result.skipped:
        lines.append(f"Skipped {plural(len(result.skipped), 'file')} (nothing was overwritten):")
        lines.extend(f"    {item['file']}: {item['reason']}" for item in result.skipped)
    lines.append(f"Log saved to {result.log_path}")
    return "\n".join(lines)


def main(argv=None, ask=input) -> int:
    parser = argparse.ArgumentParser(prog="tidy", description="Organize messy folders with rules.")
    commands = parser.add_subparsers(dest="command", required=True)

    plan_cmd = commands.add_parser("plan", help="preview where files would go (moves nothing)")
    run_cmd = commands.add_parser("run", help="move files into their folders (asks first)")
    for cmd in (plan_cmd, run_cmd):
        cmd.add_argument("folder", nargs="?", default="~/Downloads",
                         help="folder to organize (default: ~/Downloads)")
        cmd.add_argument("--rules", help="rules file (default: rules.yaml, else example-rules.yaml)")
    run_cmd.add_argument("--yes", action="store_true", help="don't ask for confirmation")

    args = parser.parse_args(argv)

    folder = Path(args.folder).expanduser().resolve()
    if not folder.is_dir():
        parser.error(f"not a folder: {folder}")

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
    total = sum(len(files) for files in plan.values())
    if total == 0:
        return 0
    if not args.yes:
        answer = ask(f"\nMove {plural(total, 'file')}? (y/n) ")
        if answer.strip().lower() not in ("y", "yes"):
            print("Cancelled. Nothing was moved.")
            return 1

    print()
    print(format_result(run_plan(folder, plan)))
    return 0
