"""Create a fake messy Downloads folder to try Tidy on safely.

    python3 demo/make_demo_folder.py            # creates ~/tidy-demo
    python3 demo/make_demo_folder.py SOME/PATH  # or anywhere you like

It refuses to use a folder that already has files in it, so it can never
overwrite anything real.
"""

import argparse
import os
import sys
import time
from pathlib import Path

DAY = 24 * 60 * 60

# (file name, contents, age in days). Same contents = an exact duplicate.
DEMO_FILES = [
    ("Lecture 4 - Supply Chains.pdf", "lecture 4 slides", 20),
    ("Lecture 5 - Lean Basics.pdf", "lecture 5 slides", 13),
    ("Homework 3.docx", "homework 3", 9),
    ("Syllabus Fall.pdf", "the syllabus", 60),
    ("Resume.pdf", "resume, final version", 30),
    ("Resume (1).pdf", "resume, final version", 12),       # exact copy of Resume.pdf
    ("Resume copy.pdf", "resume, final version", 5),       # another exact copy
    ("Resume_v2_draft.docx", "resume, older draft", 45),   # different contents: NOT a copy
    ("Cover Letter - Internship.docx", "cover letter", 7),
    ("bank statement oct.pdf", "statement", 35),
    ("receipt-headphones.pdf", "receipt", 3),
    ("IMG_2041.HEIC", "photo bytes 1", 15),
    ("Screenshot 2026-12-01.png", "screenshot bytes", 8),
    ("Screenshot 2026-12-01 2.png", "screenshot bytes", 8), # exact copy
    ("zoom-installer.pkg", "installer bytes", 90),
    ("SomeApp.dmg", "disk image bytes", 120),
    ("project-files.zip", "zip bytes", 25),
    ("notes.txt", "some notes", 2),
    ("budget.xlsx", "spreadsheet bytes", 16),
    ("mystery-file.abc", "???", 40),
]


def make_demo_folder(folder: Path) -> int:
    """Fill an empty (or new) folder with the demo files. Returns how many were made."""
    if folder.exists() and any(folder.iterdir()):
        raise FileExistsError(f"{folder} already has files in it; pick an empty or new folder")
    folder.mkdir(parents=True, exist_ok=True)
    now = time.time()
    for name, contents, age_days in DEMO_FILES:
        path = folder / name
        path.write_text(contents)
        stamp = now - age_days * DAY
        os.utime(path, (stamp, stamp))  # make older files look older
    return len(DEMO_FILES)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Create a fake messy folder for trying Tidy.")
    parser.add_argument("folder", nargs="?", default="~/tidy-demo")
    folder = Path(parser.parse_args(argv).folder).expanduser().resolve()
    try:
        count = make_demo_folder(folder)
    except FileExistsError as error:
        print(f"make_demo_folder: {error}", file=sys.stderr)
        return 2
    print(f"Created {count} messy demo files in {folder}")
    print(f"Next: python3 -m tidy plan {folder} --rules example-rules.yaml")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
