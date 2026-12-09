"""Find files with identical contents and decide which copy to keep.

Two files are duplicates only if every byte is the same. We check that with a
SHA-256 fingerprint ("hash"): identical files always get the same fingerprint,
and different files practically never do.
"""

import hashlib
import re
from pathlib import Path
from typing import Dict, List

# Copy markers that browsers and macOS add to names, just before the extension:
# "Resume (1).pdf", "Notes 2.pdf", "Photo copy.png", "Photo copy 3.png"
COPY_MARKER = re.compile(r"( \(\d+\)| \d+| copy( \d+)?)$", re.IGNORECASE)


def fingerprint(path: Path) -> str:
    """Return the SHA-256 hash of a file, reading it in chunks so big files are fine."""
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def keep_order(path: Path):
    """Sort key: the copy we keep comes first.

    1. Clean names before names with copy markers.
    2. Older files before newer ones.
    3. Shorter names, then alphabetical, so ties always break the same way.
    """
    has_marker = bool(COPY_MARKER.search(path.stem))
    return (has_marker, path.stat().st_mtime, len(path.name), path.name)


def find_duplicates(files: List[Path]) -> Dict[Path, Path]:
    """Return {extra copy: the file being kept} for every exact duplicate."""
    # Only files with the same size can be identical, so group by size first
    # and only fingerprint files that share a size with another file.
    by_size: Dict[int, List[Path]] = {}
    for path in files:
        by_size.setdefault(path.stat().st_size, []).append(path)

    duplicates: Dict[Path, Path] = {}
    for same_size in by_size.values():
        if len(same_size) < 2:
            continue
        by_hash: Dict[str, List[Path]] = {}
        for path in same_size:
            by_hash.setdefault(fingerprint(path), []).append(path)
        for copies in by_hash.values():
            if len(copies) < 2:
                continue
            keeper, *extras = sorted(copies, key=keep_order)
            for extra in extras:
                duplicates[extra] = keeper
    return duplicates
