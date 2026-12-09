"""Carry out a plan: move each file into its destination folder.

Safety rules this module follows:
- It never deletes anything (there is no delete call anywhere in Tidy).
- It never overwrites: if the destination already has a file with that name, it skips.
- It logs every move to <folder>/.tidy/logs/ so `tidy undo` can reverse it.
- Duplicates get extra checks: right before an extra copy moves, both it and the
  kept copy are fingerprinted again. If they no longer match, it's skipped.
"""

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from tidy.duplicates import fingerprint
from tidy.planner import DUPLICATES_DEST, Plan

LOG_DIR = Path(".tidy") / "logs"
DUPLICATES_TEXT_LOG = "DUPLICATES-LOG.txt"

TO_DELETE_README = """\
This folder was made by Tidy.

Tidy NEVER deletes files. Everything in here was only MOVED here, so you can
review it and decide for yourself.

- installers/ and similar: files your rules marked as probably not needed.
- duplicates/: exact copies (byte-for-byte identical) of files Tidy kept.
  duplicates/DUPLICATES-LOG.txt says what each one is a copy of and where
  the kept copy is.

Changed your mind? Run `python3 -m tidy undo` to put the last run back.
When you're sure, delete these files yourself.
"""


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

    # Regular files first, so we know where each kept copy ends up
    # before checking its duplicates against it.
    new_home: Dict[Path, Path] = {}
    for dest, files in plan.items():
        if dest == DUPLICATES_DEST:
            continue
        for source in files:
            target = _move(folder, source, folder / dest, result)
            if target:
                new_home[source] = target

    for source in plan.get(DUPLICATES_DEST, []):
        keeper = plan.duplicates[source]
        kept_at = new_home.get(keeper, keeper)
        if not _still_identical(source, kept_at):
            result.skipped.append({
                "file": source.name,
                "reason": f"couldn't re-confirm it's an exact copy of {keeper.name}, so it stayed put",
            })
            _save_log(result, folder)
            continue
        target = _move(folder, source, folder / DUPLICATES_DEST, result,
                       duplicate_of=str(kept_at.relative_to(folder)))
        if target:
            _record_duplicate(folder, source.name, kept_at)

    _save_log(result, folder)
    return result


def _move(folder: Path, source: Path, target_dir: Path, result: RunResult, duplicate_of: str = ""):
    """Move one file, never overwriting. Logs it and returns the new path, or None if skipped."""
    target = target_dir / source.name
    if not source.is_file():
        result.skipped.append({"file": source.name, "reason": "no longer there (moved or renamed since the plan)"})
        _save_log(result, folder)
        return None
    if target.exists():
        where = target.relative_to(folder)
        result.skipped.append({"file": source.name, "reason": f"{where} already exists"})
        _save_log(result, folder)
        return None
    target_dir.mkdir(parents=True, exist_ok=True)
    source.rename(target)
    entry = {"from": str(source.relative_to(folder)), "to": str(target.relative_to(folder))}
    if duplicate_of:
        entry["duplicate_of"] = duplicate_of
    result.moved.append(entry)
    _save_log(result, folder)  # save after every move, so the record is never behind
    return target


def _still_identical(copy: Path, kept: Path) -> bool:
    """Failsafe: both files still exist and still have exactly the same contents."""
    return copy.is_file() and kept.is_file() and fingerprint(copy) == fingerprint(kept)


def note_in_duplicates_log(folder: Path, line: str) -> None:
    """Add one line to the plain-English duplicates log (it's only ever appended to)."""
    dup_dir = folder / DUPLICATES_DEST
    dup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    with (dup_dir / DUPLICATES_TEXT_LOG).open("a") as log:
        log.write(f"{stamp}  {line}\n")


def _record_duplicate(folder: Path, name: str, kept_at: Path) -> None:
    """Document a moved duplicate in plain English, and leave a README if there isn't one."""
    readme = folder / "_to_delete" / "README.txt"
    if not readme.exists():  # written once, never overwritten
        readme.write_text(TO_DELETE_README)
    note_in_duplicates_log(
        folder,
        f"Moved '{name}' here. It is an exact copy of '{kept_at.relative_to(folder)}', "
        "which was kept. Nothing was deleted.",
    )
