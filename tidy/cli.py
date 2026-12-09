"""The command line: `python3 -m tidy plan <folder> [--rules FILE]`."""

import argparse
import sys
from pathlib import Path

from tidy.planner import Plan, build_plan
from tidy.rules import RulesError, find_rules_file, load_rules


def format_plan(folder: Path, plan: Plan, fallback: str) -> str:
    """Turn a plan into text that's easy to skim."""
    lines = [f"Tidy plan for: {folder}", "Nothing will be moved. This is only a preview.", ""]
    total = sum(len(files) for files in plan.values())
    if total == 0:
        lines.append("No files to organize here.")
        return "\n".join(lines)

    # Alphabetical, but the fallback folder (unmatched files) goes last.
    for dest in sorted(plan, key=lambda d: (d == fallback, d.lower())):
        files = plan[dest]
        label = "file" if len(files) == 1 else "files"
        lines.append(f"{dest}/  ({len(files)} {label})")
        lines.extend(f"    {file.name}" for file in files)
        lines.append("")

    lines.append(f"Total: {total} files would go into {len(plan)} folders.")
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="tidy", description="Organize messy folders with rules.")
    commands = parser.add_subparsers(dest="command", required=True)

    plan_cmd = commands.add_parser("plan", help="preview where files would go (moves nothing)")
    plan_cmd.add_argument("folder", nargs="?", default="~/Downloads",
                          help="folder to preview (default: ~/Downloads)")
    plan_cmd.add_argument("--rules", help="rules file (default: rules.yaml, else example-rules.yaml)")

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

    print(format_plan(folder, build_plan(folder, rules), rules.fallback))
    return 0
