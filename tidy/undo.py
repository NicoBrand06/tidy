"""Undo the most recent `tidy run` by reading its log and moving files back.

Same safety rules as running: never delete, never overwrite, record everything.
The log itself is kept; undo adds an "undone" section to it.
"""

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from tidy.mover import LOG_DIR, note_in_duplicates_log


class UndoError(Exception):
    """There's nothing to undo, or the log can't be read."""


@dataclass
class UndoResult:
    log_path: Path
    restored: List[dict] = field(default_factory=list)  # [{"from": ..., "to": ...}]
    skipped: List[dict] = field(default_factory=list)   # [{"file": ..., "reason": ...}]


def find_last_run(folder: Path) -> Optional[Path]:
    """Return the newest log that hasn't been undone yet, or None."""
    log_dir = folder / LOG_DIR
    if not log_dir.is_dir():
        return None
    # File names start with the date and time, so sorting by name sorts by time.
    # Sort by modification time too, in case two logs share the same second.
    logs = sorted(log_dir.glob("*.json"), key=lambda p: (p.stat().st_mtime, p.name), reverse=True)
    for log_path in logs:
        if "undone" not in read_log(log_path):
            return log_path
    return None


def read_log(log_path: Path) -> dict:
    try:
        return json.loads(log_path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise UndoError(f"can't read log {log_path.name}: {error}")


def undo_run(folder: Path, log_path: Path) -> UndoResult:
    """Move every file from the log back to where it was, newest move first."""
    log = read_log(log_path)
    result = UndoResult(log_path=log_path)

    def save():
        log["undone"] = {
            "at": datetime.now().strftime("%Y-%m-%d_%H-%M-%S"),
            "restored": result.restored,
            "skipped": result.skipped,
        }
        log_path.write_text(json.dumps(log, indent=2))

    save()  # mark the log right away, so a crash can't lead to undoing it twice
    for move in reversed(log.get("moved", [])):
        current = folder / move["to"]    # where the run put it
        original = folder / move["from"]  # where it started
        if not current.exists():
            result.skipped.append({"file": move["to"], "reason": "no longer there (moved or renamed since)"})
        elif original.exists():
            result.skipped.append({"file": move["to"], "reason": f"{move['from']} already exists again"})
        else:
            original.parent.mkdir(parents=True, exist_ok=True)
            current.rename(original)
            result.restored.append({"from": move["to"], "to": move["from"]})
            if "duplicate_of" in move:
                note_in_duplicates_log(folder, f"Undo: put '{move['from']}' back where it was.")
        save()
    return result
