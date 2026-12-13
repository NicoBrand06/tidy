"""Guided mode (`tidy` on its own), `tidy rules`, `tidy demo`, and the installer's safety rules."""

import re
from pathlib import Path

import pytest

import tidy.cli
from tidy.cli import clean_dragged_path, main


def answers(*replies):
    """A fake keyboard: each question gets the next reply."""
    queue = list(replies)

    def ask(question):
        print(question, end="")
        return queue.pop(0)

    return ask


# --- Dragged and typed paths ---

@pytest.mark.parametrize("typed, expected", [
    ("/Users/nico/My\\ Files ", "/Users/nico/My Files"),  # Finder drag: escaped spaces
    ("'/Users/nico/My Files'", "/Users/nico/My Files"),   # wrapped in quotes
    ('"/Users/nico/My Files"', "/Users/nico/My Files"),
    ("  ~/Downloads  ", "~/Downloads"),
    ("", ""),
])
def test_clean_dragged_path(typed, expected):
    assert clean_dragged_path(typed) == expected


# --- Guided mode ---

def picks(*choices):
    """Fake arrow-key menus: each menu gets the next choice (an option's text, or None to back out).

    Also records every menu shown, so tests can check what was offered.
    """
    queue = list(choices)
    shown = []

    def pick(title, options):
        shown.append((title, options))
        choice = queue.pop(0)
        if choice is None:
            return None
        matches = [i for i, option in enumerate(options) if option.startswith(choice)]
        assert matches, f"{choice!r} not offered in {title!r}: {options}"
        return matches[0]

    pick.shown = shown
    return pick


@pytest.fixture
def home(tmp_path, monkeypatch):
    """A fake home folder with a messy Downloads and an empty Desktop."""
    home = tmp_path / "home"
    downloads = home / "Downloads"
    downloads.mkdir(parents=True)
    (home / "Desktop").mkdir()
    for name in ["Lecture 3.pdf", "Resume.pdf", "photo.JPG", "song.mp3", "weird.xyz"]:
        (downloads / name).write_text("fake " + name)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setattr(tidy.cli, "DEMO_FOLDER", str(home / "tidy-demo"))
    monkeypatch.chdir(tmp_path)  # no rules.yaml here, so the built-in sorting is used
    return home


def test_folder_list_shows_only_folders_that_exist(home, capsys):
    pick = picks(None)
    assert main([], pick=pick) == 1
    title, options = pick.shown[0]
    assert options[:2] == ["Downloads", "Desktop"]  # no Documents folder in this fake home
    assert "Practice folder" in options[2] and "Another folder" in options[3]
    assert "Nothing was moved" in capsys.readouterr().out


def test_guided_sorts_downloads_with_no_setup(home, capsys):
    assert main([], pick=picks("Downloads", "Looks good")) == 0
    downloads = home / "Downloads"
    assert (downloads / "School" / "Lecture 3.pdf").exists()
    assert (downloads / "Career" / "Resumes" / "Resume.pdf").exists()
    assert (downloads / "Images" / "photo.JPG").exists()
    assert (downloads / "Audio" / "song.mp3").exists()
    assert (downloads / "Misc" / "weird.xyz").exists()
    assert "tidy undo" in capsys.readouterr().out


def test_guided_cancel_moves_nothing(home, capsys):
    before = sorted(p.name for p in (home / "Downloads").iterdir())
    assert main([], pick=picks("Downloads", "Cancel")) == 1
    assert sorted(p.name for p in (home / "Downloads").iterdir()) == before


def test_correct_a_file_to_another_folder(home):
    pick = picks("Downloads", "Change", "weird.xyz", "Documents/", "Looks good")
    assert main([], pick=pick) == 0
    assert (home / "Downloads" / "Documents" / "weird.xyz").exists()
    # The folder it was already going to isn't offered as a "new" home.
    where_options = pick.shown[3][1]
    assert "Misc/" not in where_options and "_to_delete/duplicates/" not in where_options


def test_correct_a_file_to_a_new_folder(home):
    pick = picks("Downloads", "Change", "song.mp3", "A new folder", "Looks good")
    assert main([], ask=answers("Music/Favorites"), pick=pick) == 0
    assert (home / "Downloads" / "Music" / "Favorites" / "song.mp3").exists()


def test_new_folder_name_cant_escape_the_folder(home, capsys):
    pick = picks("Downloads", "Change", "song.mp3", "A new folder", "Looks good")
    assert main([], ask=answers("../../Elsewhere"), pick=pick) == 0
    assert "must be a folder inside" in capsys.readouterr().out
    assert (home / "Downloads" / "Audio" / "song.mp3").exists()  # its original plan
    assert not (home / "Elsewhere").exists()


def test_correct_a_file_to_stay_put(home):
    pick = picks("Downloads", "Change", "Resume.pdf", "Leave it", "Looks good")
    assert main([], pick=pick) == 0
    assert (home / "Downloads" / "Resume.pdf").exists()


def test_practice_folder_is_made_and_sorted(home, capsys):
    assert main([], pick=picks("Practice", "Looks good")) == 0
    demo = home / "tidy-demo"
    assert (demo / "_to_delete" / "duplicates" / "Resume (1).pdf").exists()
    assert "Made a practice folder" in capsys.readouterr().out


def test_another_folder_handles_dragged_paths_and_typos(home, tmp_path, capsys):
    messy = tmp_path / "My Stuff"
    messy.mkdir()
    (messy / "notes.txt").write_text("hi")
    dragged = str(messy).replace(" ", "\\ ") + " "
    pick = picks("Another", "Looks good")
    assert main([], ask=answers(str(tmp_path / "typo"), dragged), pick=pick) == 0
    assert "can't find the folder" in capsys.readouterr().err
    assert (messy / "Documents" / "notes.txt").exists()


def test_guided_ctrl_c_cancels(home, capsys):
    def press_ctrl_c(title, options):
        raise KeyboardInterrupt

    assert main([], pick=press_ctrl_c) == 1
    assert "Nothing was moved" in capsys.readouterr().out


# --- tidy rules / tidy demo ---

def test_rules_command_makes_then_finds_personal_rules(tidy_home, capsys):
    assert main(["rules"]) == 0
    assert "Made your own rules file" in capsys.readouterr().out
    (tidy_home / "rules.yaml").write_text("rules: []  # edited")
    assert main(["rules"]) == 0
    assert "Your rules file" in capsys.readouterr().out
    assert (tidy_home / "rules.yaml").read_text() == "rules: []  # edited"


def test_demo_command_refuses_a_folder_with_files(tmp_path, capsys):
    (tmp_path / "important.txt").write_text("real work")
    assert main(["demo", str(tmp_path)]) == 2
    assert (tmp_path / "important.txt").read_text() == "real work"


# --- Installer safety (read the script, since running it needs the internet) ---

INSTALLER = (Path(__file__).resolve().parent.parent / "install.sh").read_text()


def test_installer_never_deletes_or_force_replaces():
    risky = {
        r"\brm\s": "delete files",
        r"\bln\s+-\w*f": "force-replace a link",
        r"--force": "force anything",
        r"(?<!>)>\s*\"\$profile\"": "overwrite your shell startup file (only >> is allowed)",
    }
    for pattern, why in risky.items():
        assert not re.search(pattern, INSTALLER), f"install.sh must never {why}"


def test_installer_runs_only_after_fully_downloaded():
    """Everything is inside main(), called on the last line, so a cut-off download can't run."""
    assert INSTALLER.rstrip().splitlines()[-1] == 'main "$@"'


def test_blank_new_folder_name_changes_nothing(home, capsys):
    pick = picks("Downloads", "Change", "song.mp3", "A new folder", "Looks good")
    assert main([], ask=answers(""), pick=pick) == 0
    assert "nothing changed" in capsys.readouterr().out
    assert (home / "Downloads" / "Audio" / "song.mp3").exists()
