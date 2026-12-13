"""Build a plan: which file in a folder would go to which destination.

Planning only reads the folder. It never moves, renames, or deletes anything.
"""

from pathlib import Path
from typing import Dict, Optional

from tidy.duplicates import find_duplicates
from tidy.rules import RuleSet

# Files Tidy itself creates. They're never planned or moved.
# `_organize_log.json` is the log from the original one-off prototype script.
TIDY_OWN_FILES = {"_organize_log.json"}

# Where extra copies of duplicate files go, for the user to review.
DUPLICATES_DEST = "_to_delete/duplicates"


class Plan(dict):
    """Maps each destination folder to the files that would go there,
    e.g. {"School": [Path(".../lecture.pdf")], "Misc": [...]}.

    It also remembers duplicates: {extra copy: the file being kept}.
    """

    def __init__(self):
        super().__init__()
        self.duplicates: Dict[Path, Path] = {}

    def total(self) -> int:
        return sum(len(files) for files in self.values())


def build_plan(folder: Path, rules: RuleSet, find_dupes: bool = True) -> Plan:
    """Group the files directly inside `folder` by where they should go.

    Hidden files (including Tidy's `.tidy/` log folder), subfolders, Tidy's own
    files, and anything in the `skip` list are left out. Extra copies of
    duplicate files go to `_to_delete/duplicates`; the kept copy follows the rules.
    """
    files = [
        item for item in sorted(folder.iterdir())
        if not item.name.startswith(".")
        and item.name not in TIDY_OWN_FILES
        and not rules.should_skip(item.name)
        and item.is_file()  # subfolders stay where they are in v1
    ]

    plan = Plan()
    plan.duplicates = find_duplicates(files) if find_dupes else {}
    for item in files:
        dest = DUPLICATES_DEST if item in plan.duplicates else rules.destination_for(item.name)
        plan.setdefault(dest, []).append(item)
    return plan


def change_destination(plan: Plan, file: Path, new_dest: Optional[str]) -> None:
    """Correct the plan for one file: send it to `new_dest`, or leave it put if None.

    Only the plan changes; nothing on disk moves until the plan is run. A duplicate
    the person sends somewhere else is treated as a regular file from then on.
    """
    if new_dest == DUPLICATES_DEST and file not in plan.duplicates:
        raise ValueError(f"{file.name} isn't an exact copy of anything, so it can't go there")
    for dest in list(plan):
        if file in plan[dest]:
            plan[dest].remove(file)
            if not plan[dest]:
                del plan[dest]  # no empty folders in the plan
            break
    else:
        raise ValueError(f"{file.name} isn't in the plan")

    if new_dest != DUPLICATES_DEST:
        plan.duplicates.pop(file, None)
    if new_dest is not None:
        plan.setdefault(new_dest, []).append(file)
