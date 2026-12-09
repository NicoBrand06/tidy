"""Carry out a plan: move each file into its destination folder.

Safety rules this module follows:
- It never deletes anything (there is no delete call anywhere in Tidy).
- It never overwrites: if the destination already has a file with that name, it skips.
- It logs every move to <folder>/.tidy/logs/ so `tidy undo` can reverse it.
"""

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List

from tidy.planner import Plan

LOG_DIR = Path(".tidy") / "logs"


@dataclass
class RunResult:
    log_path: Path
    moved: List[dict] = field(default_factory=list)    # [{"from": ..., "to": ...}]
    skipped: List[dict] = field(default_factory=list)  # [{"file": ..., "reason": ...}]


def _save_log(result: RunResult, folder: Path) -> None:
    """Write the log file. Paths are relative to the folder so the log stays readable."""
    data = {
        "folder": str(folder),
        "created": result.log_path.stem,
        "moved": result.moved,
        "skipped": result.skipped,
    }
    result.log_path.write_text(json.dumps(data, indent=2))


def run_plan(folder: Path, plan: Plan) -> RunResult:
    """Move every file in the plan. Returns what moved, what was skipped, and the log path."""
    log_dir = folder / LOG_DIR
    log_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    log_path = log_dir / f"{stamp}.json"
    counter = 2
    while log_path.exists():  # two runs in the same second: never overwrite a log
        log_path = log_dir / f"{stamp}_{counter}.json"
        counter += 1
    result = RunResult(log_path=log_path)
    _save_log(result, folder)  # create the log before the first move

    for dest, files in plan.items():
        target_dir = folder / dest
        for source in files:
            target = target_dir / source.name
            if target.exists():
                result.skipped.append({"file": source.name, "reason": f"{dest}/{source.name} already exists"})
                continue
            target_dir.mkdir(parents=True, exist_ok=True)
            source.rename(target)
            result.moved.append({
                "from": str(source.relative_to(folder)),
                "to": str(target.relative_to(folder)),
            })
            _save_log(result, folder)  # save after every move, so the record is never behind

    _save_log(result, folder)
    return result
