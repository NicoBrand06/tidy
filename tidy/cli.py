"""The command line: `tidy` (guided), or `tidy plan|run|undo <folder>` and `tidy rules`."""

import argparse
import re
import shlex
import sys
from pathlib import Path

from tidy.demo import make_demo_folder
from tidy.mover import run_plan
from tidy.menu import choose
from tidy.planner import DUPLICATES_DEST, Plan, build_plan, change_destination
from tidy.rules import (EXAMPLE_RULES, RulesError, check_dest, find_rules_file, load_rules,
                        make_personal_rules)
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


def main(argv=None, ask=input, pick=None) -> int:
    """Run Tidy, turning common problems into plain-English messages."""
    try:
        return _main(argv, ask, pick)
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
            "so `tidy undo` can put it back.",
            file=sys.stderr,
        )
        return 130


def clean_dragged_path(text: str) -> str:
    """Tidy up a path typed or dragged into Terminal.

    Dragging a folder from Finder pastes something like `/Users/nico/My\\ Files `
    (backslash before each space, a trailing space), and some apps wrap it in quotes.
    """
    text = text.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "'\"":
        return text[1:-1]
    return re.sub(r"\\(.)", r"\1", text)


def resolve_folder(text: str):
    """Turn what the user gave into a real folder, or print why not and return None."""
    folder = Path(text).expanduser().resolve()
    if not folder.is_dir():
        print(
            f"tidy: can't find the folder {folder}\n"
            "Check the spelling. Tip: type the command, then drag the folder from Finder "
            "into Terminal to paste its exact path.",
            file=sys.stderr,
        )
        return None
    return folder


def organize(folder: Path, rules_option, preview: bool, yes: bool, ask) -> int:
    """Preview a folder, and unless it's only a preview, move files after a y/n."""
    try:
        rules_path = find_rules_file(rules_option, Path.cwd())
        rules = load_rules(rules_path)
    except RulesError as error:
        print(f"tidy: {error}", file=sys.stderr)
        return 2

    if rules_path == EXAMPLE_RULES:
        print("Using Tidy's example rules. Run `tidy rules` to make your own.\n")

    plan = build_plan(folder, rules)
    print(format_plan(folder, plan, rules.fallback, preview=preview))

    if preview:
        return 0
    total = plan.total()
    if total == 0:
        return 0
    if not yes and not confirm(ask, f"\nMove {plural(total, 'file')}? (y/n) "):
        print("Cancelled. Nothing was moved.")
        return 1

    print()
    print(format_result(run_plan(folder, plan)))
    return 0


def rules_command() -> int:
    """Handle `tidy rules`: make (or find) your personal rules file and say where it is."""
    path, created = make_personal_rules()
    if created:
        print(f"Made your own rules file: {path}")
        print("It starts as a copy of the example rules. Edit it to fit your files.")
    else:
        print(f"Your rules file: {path}")
    print(f"Open it in TextEdit with:  open -e {path}")
    return 0


DEMO_FOLDER = "~/tidy-demo"


def demo_command(where: str) -> int:
    """Handle `tidy demo`: make a practice folder full of fake messy files."""
    folder = Path(where).expanduser().resolve()
    try:
        count = make_demo_folder(folder)
    except FileExistsError as error:
        print(f"tidy: {error}", file=sys.stderr)
        return 2
    print(f"Made a practice folder with {count} fake messy files: {folder}")
    return 0


WELCOME = """\
Tidy sorts a messy folder into subfolders. There's nothing to set up.
  - It shows you the plan first, and you can change anything before it moves.
  - It never deletes or overwrites a file. Duplicates go to _to_delete/ for you to check.
  - Every move is logged, so `tidy undo` can put everything back.
"""

# The usual messy places, offered first. Only the ones that exist are listed.
HOME_FOLDERS = ["Downloads", "Desktop", "Documents"]
PRACTICE = "Practice folder (fake files, safe to try)"
ANOTHER = "Another folder... (type or drag one in)"


def pick_folder(pick, ask):
    """Ask which folder to tidy, from a list. Returns a folder, or None to stop."""
    home = Path("~").expanduser()
    folders = [home / name for name in HOME_FOLDERS if (home / name).is_dir()]
    options = [folder.name for folder in folders] + [PRACTICE, ANOTHER]

    choice = pick("Which folder should I tidy?", options)
    if choice is None:
        return None
    if choice < len(folders):
        return folders[choice].resolve()
    if options[choice] == PRACTICE:
        practice = Path(DEMO_FOLDER).expanduser()
        if not (practice.is_dir() and any(practice.iterdir())):
            demo_command(DEMO_FOLDER)
        return practice.resolve()
    while True:
        typed = clean_dragged_path(ask(
            "Type the folder's path, or drag it here from Finder (or just Enter to go back): "))
        if not typed:
            return pick_folder(pick, ask)  # back to the list
        folder = resolve_folder(typed)
        if folder is not None:
            return folder


def change_a_file(plan: Plan, rules, pick, ask) -> None:
    """Let the person send one file somewhere else (or nowhere) before anything moves."""
    planned = sorted(
        ((file, dest) for dest, files in plan.items() for file in files),
        key=lambda pair: pair[0].name.lower(),
    )
    choice = pick("Which file?", [f"{file.name}  ->  {dest}/" for file, dest in planned])
    if choice is None:
        return
    file, current = planned[choice]

    # Every folder Tidy knows about, except where it's already going.
    known = set(plan) | {rule.dest for rule in rules.rules} | {rules.fallback}
    known -= {current, DUPLICATES_DEST}
    folders = sorted(known, key=lambda dest: (dest.startswith("_"), dest.lower()))  # _to_delete last
    new_folder, leave_it = "A new folder... (type its name)", "Leave it where it is (don't move it)"
    options = [f"{dest}/" for dest in folders] + [new_folder, leave_it]

    print()
    choice = pick(f"Where should {file.name} go?", options)
    if choice is None:
        return
    if options[choice] == leave_it:
        change_destination(plan, file, None)
        print(f"OK: {file.name} will stay where it is.\n")
        return
    if options[choice] == new_folder:
        name = ask("Name the new folder (like School/Spring or Photos): ").strip().strip("/")
        if not name:
            print("No name given, so nothing changed.\n")
            return
        try:
            check_dest(name, "That name")
        except RulesError as error:
            print(f"tidy: {error}\n")
            return
        dest = name
    else:
        dest = folders[choice]
    change_destination(plan, file, dest)
    print(f"OK: {file.name} will go to {dest}/\n")


def guided(ask, pick=None) -> int:
    """`tidy` with nothing after it: pick and correct with the arrow keys, no commands."""
    if pick is None:
        def pick(title, options):
            return choose(title, options, ask)

    print(WELCOME)
    try:
        folder = pick_folder(pick, ask)
        if folder is None:
            print("Cancelled. Nothing was moved.")
            return 1
        rules = load_rules(find_rules_file(None, Path.cwd()))
        plan = build_plan(folder, rules)
        print()
        print(format_plan(folder, plan, rules.fallback))
        if plan.total() == 0:
            return 0

        while True:
            print()
            total = plan.total()
            choice = pick("What next?", [
                f"Looks good: move {plural(total, 'file')}",
                "Change where a file goes",
                "Cancel (nothing moves)",
            ])
            if choice == 1:
                print()
                change_a_file(plan, rules, pick, ask)
                print(format_plan(folder, plan, rules.fallback))
                if plan.total() == 0:
                    print("\nNothing left to move.")
                    return 0
                continue
            if choice != 0:
                print("Cancelled. Nothing was moved.")
                return 1
            break
    except (KeyboardInterrupt, EOFError):
        print("\nCancelled. Nothing was moved.")
        return 1
    except RulesError as error:
        print(f"tidy: {error}", file=sys.stderr)
        return 2

    print()
    print(format_result(run_plan(folder, plan)))
    print(f"\nChanged your mind? Run:  tidy undo {shlex.quote(str(folder))}")
    print("Want Tidy to sort things differently every time? Run:  tidy rules")
    return 0


def _main(argv, ask, pick=None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if not argv:
        return guided(ask, pick)

    parser = argparse.ArgumentParser(
        prog="tidy",
        description="Organize messy folders with rules. Run `tidy` on its own for a guided cleanup.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    plan_cmd = commands.add_parser("plan", help="preview where files would go (moves nothing)")
    run_cmd = commands.add_parser("run", help="move files into their folders (asks first)")
    for cmd in (plan_cmd, run_cmd):
        cmd.add_argument("folder", nargs="?", default="~/Downloads",
                         help="folder to organize (default: ~/Downloads)")
        cmd.add_argument("--rules", help="rules file (default: your ~/.tidy/rules.yaml, "
                                         "else the example rules)")
    run_cmd.add_argument("--yes", action="store_true", help="don't ask for confirmation")
    undo_cmd = commands.add_parser("undo", help="put back the files from the last run (asks first)")
    undo_cmd.add_argument("folder", nargs="?", default="~/Downloads",
                          help="folder to undo in (default: ~/Downloads)")
    undo_cmd.add_argument("--yes", action="store_true", help="don't ask for confirmation")
    commands.add_parser("rules", help="make your own rules file and show where it is")
    web_cmd = commands.add_parser("web", help="open Tidy in your web browser (buttons, no commands)")
    web_cmd.add_argument("--no-browser", action="store_true", help="don't open the browser")
    demo_cmd = commands.add_parser("demo", help="make a practice folder of fake messy files")
    demo_cmd.add_argument("folder", nargs="?", default=DEMO_FOLDER,
                          help=f"where to make it (default: {DEMO_FOLDER})")

    args = parser.parse_args(argv)

    if args.command == "rules":
        return rules_command()
    if args.command == "web":
        from tidy.web import serve  # only loaded when needed
        return serve(open_browser=not args.no_browser)
    if args.command == "demo":
        status = demo_command(args.folder)
        if status == 0:
            print(f"Try it:  tidy plan {shlex.quote(str(Path(args.folder).expanduser().resolve()))}")
        return status

    folder = resolve_folder(args.folder)
    if folder is None:
        return 2

    if args.command == "undo":
        return undo_command(folder, args.yes, ask)
    return organize(folder, args.rules, preview=args.command == "plan",
                    yes=getattr(args, "yes", False), ask=ask)
