"""Build a plan: which file in a folder would go to which destination.

Planning only reads the folder. It never moves, renames, or deletes anything.
"""

from pathlib import Path
from typing import Dict, List

from tidy.rules import RuleSet

# Files Tidy itself creates. They're never planned or moved.
# `_organize_log.json` is the log from the original one-off prototype script.
TIDY_OWN_FILES = {"_organize_log.json"}

# A plan maps each destination folder to the files that would go there,
# e.g. {"School": [Path(".../lecture.pdf")], "Misc": [...]}
Plan = Dict[str, List[Path]]


def build_plan(folder: Path, rules: RuleSet) -> Plan:
    """Group the files directly inside `folder` by where the rules send them.

    Hidden files (including Tidy's `.tidy/` log folder), subfolders, Tidy's own
    files, and anything in the `skip` list are left out.
    """
    plan: Plan = {}
    for item in sorted(folder.iterdir()):
        if item.name.startswith(".") or item.name in TIDY_OWN_FILES or rules.should_skip(item.name):
            continue
        if not item.is_file():
            continue  # subfolders stay where they are in v1
        plan.setdefault(rules.destination_for(item.name), []).append(item)
    return plan
