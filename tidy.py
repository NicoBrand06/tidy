"""Tidy: preview how a messy folder would be organized by file type.

Step 1 is a DRY RUN only. It looks at the files in one folder and prints
where each file *would* go. It never moves, renames, or deletes anything.

Usage:
    python3 tidy.py                 # preview your Downloads folder
    python3 tidy.py ~/Desktop       # preview any other folder
"""

import argparse
from pathlib import Path

# Each category maps to the file extensions that belong in it.
# Extensions are lowercase and include the dot, so ".JPG" and ".jpg" match the same way.
CATEGORIES = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".heic", ".webp", ".svg", ".bmp", ".tiff"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".rtf", ".pages", ".md", ".odt"},
    "Spreadsheets": {".xls", ".xlsx", ".csv", ".numbers"},
    "Presentations": {".ppt", ".pptx", ".key"},
    "Installers": {".dmg", ".pkg", ".app", ".exe", ".msi"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"},
    "Audio": {".mp3", ".wav", ".m4a", ".aac", ".flac"},
    "Video": {".mp4", ".mov", ".avi", ".mkv", ".webm"},
    "Code": {".py", ".js", ".html", ".css", ".json", ".ipynb"},
}

# Anything we don't recognize goes here, so no file is ever left out of the plan.
OTHER = "Other"


def category_for(path):
    """Return the category name for a file, based on its extension."""
    extension = path.suffix.lower()
    for category, extensions in CATEGORIES.items():
        if extension in extensions:
            return category
    return OTHER


def build_plan(folder):
    """Group the files directly inside `folder` by category.

    Returns a dict like {"Images": [Path, Path], "Documents": [Path]}.
    Only looks at the top level: subfolders and hidden files (like .DS_Store) are skipped.
    """
    plan = {}
    for item in sorted(folder.iterdir()):
        if item.name.startswith("."):
            continue  # hidden system files, leave them alone
        if not item.is_file():
            continue  # folders stay where they are in v1
        plan.setdefault(category_for(item), []).append(item)
    return plan


def print_plan(folder, plan):
    """Show the plan in a way that's easy to skim."""
    total = sum(len(files) for files in plan.values())
    print(f"Tidy dry run for: {folder}")
    print("Nothing will be moved. This is only a preview.\n")

    if total == 0:
        print("No files to organize here.")
        return

    # Biggest categories first, so the user sees where the mess is.
    for category, files in sorted(plan.items(), key=lambda pair: -len(pair[1])):
        label = "file" if len(files) == 1 else "files"
        print(f"{category}/  ({len(files)} {label})")
        for file in files:
            print(f"    {file.name}")
        print()

    print(f"Total: {total} files would be sorted into {len(plan)} folders.")


def main():
    parser = argparse.ArgumentParser(description="Preview how Tidy would organize a folder.")
    parser.add_argument(
        "folder",
        nargs="?",
        default="~/Downloads",
        help="folder to preview (default: ~/Downloads)",
    )
    args = parser.parse_args()

    folder = Path(args.folder).expanduser().resolve()
    if not folder.is_dir():
        parser.error(f"not a folder: {folder}")

    print_plan(folder, build_plan(folder))


if __name__ == "__main__":
    main()
