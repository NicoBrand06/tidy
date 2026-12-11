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

def test_guided_mode_previews_asks_and_moves(fake_downloads, rules_file, monkeypatch, capsys):
    monkeypatch.chdir(rules_file.parent)  # so rules.yaml in this folder is used
    assert main([], ask=answers(str(fake_downloads) + " ", "y")) == 0
    out = capsys.readouterr().out
    assert "never deletes" in out
    assert "Move 6 files? (y/n)" in out
    assert "tidy undo" in out
    assert (fake_downloads / "School" / "Lecture 3 Notes.pdf").exists()


def test_guided_mode_enter_means_downloads(fake_downloads, rules_file, monkeypatch, capsys):
    # Pretend the home folder is the temp folder, so "Downloads" is the fake one.
    monkeypatch.setenv("HOME", str(fake_downloads.parent))
    monkeypatch.chdir(rules_file.parent)
    assert main([], ask=answers("", "n")) == 1
    out = capsys.readouterr().out
    assert f"Tidy plan for: {fake_downloads.resolve()}" in out
    assert "Cancelled. Nothing was moved." in out
    assert (fake_downloads / "installer.dmg").exists()


def test_guided_mode_demo_makes_a_practice_folder(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(tidy.cli, "DEMO_FOLDER", str(tmp_path / "tidy-demo"))
    monkeypatch.chdir(tmp_path)
    assert main([], ask=answers("demo", "n")) == 1
    out = capsys.readouterr().out
    assert "Made a practice folder" in out
    assert "Using Tidy's example rules" in out
    assert (tmp_path / "tidy-demo" / "Resume (1).pdf").exists()  # nothing moved


def test_guided_mode_missing_folder_gives_a_tip(tmp_path, capsys):
    assert main([], ask=answers(str(tmp_path / "nope"))) == 2
    assert "drag the folder" in capsys.readouterr().err


def test_guided_mode_ctrl_c_cancels(capsys):
    def press_ctrl_c(question):
        raise KeyboardInterrupt

    assert main([], ask=press_ctrl_c) == 1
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
