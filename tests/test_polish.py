"""Friendly error messages and the demo folder."""

import importlib.util
from pathlib import Path

import pytest

import tidy.rules
from tidy.cli import main
from tidy.rules import RulesError, find_rules_file, load_rules

DEMO_SCRIPT = Path(__file__).resolve().parent.parent / "demo" / "make_demo_folder.py"
spec = importlib.util.spec_from_file_location("make_demo_folder", DEMO_SCRIPT)
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)


# --- Error messages ---

def test_missing_folder_gives_a_tip_not_a_usage_dump(tmp_path, capsys):
    assert main(["plan", str(tmp_path / "nope")]) == 2
    err = capsys.readouterr().err
    assert "can't find the folder" in err and "drag the folder" in err


def test_permission_problem_explains_macos_settings(fake_downloads, rules_file, capsys, monkeypatch):
    def blocked(*args, **kwargs):
        raise PermissionError(1, "Operation not permitted", str(fake_downloads))
    monkeypatch.setattr("tidy.cli.build_plan", blocked)
    assert main(["plan", str(fake_downloads), "--rules", str(rules_file)]) == 2
    assert "Privacy & Security" in capsys.readouterr().err


def test_missing_pyyaml_says_how_to_fix_it(rules_file, monkeypatch):
    monkeypatch.setattr(tidy.rules, "yaml", None)
    with pytest.raises(RulesError, match="source .venv/bin/activate"):
        load_rules(rules_file)


def test_empty_rules_file_is_explained(tmp_path):
    empty = tmp_path / "rules.yaml"
    empty.write_text("")
    with pytest.raises(RulesError, match="is empty"):
        load_rules(empty)


def test_rule_errors_name_the_file(tmp_path):
    bad = tmp_path / "my-rules.yaml"
    bad.write_text("rules:\n  - match: 'x'\n")
    with pytest.raises(RulesError, match="my-rules.yaml: rule 1"):
        load_rules(bad)


def test_no_rules_file_says_where_to_run_from(tmp_path):
    with pytest.raises(RulesError, match="project folder"):
        find_rules_file(None, tmp_path)


def test_ctrl_c_at_the_question_cancels_safely(fake_downloads, rules_file, capsys):
    def press_ctrl_c(prompt):
        raise KeyboardInterrupt
    before = sorted(p.name for p in fake_downloads.iterdir())
    assert main(["run", str(fake_downloads), "--rules", str(rules_file)], ask=press_ctrl_c) == 1
    assert sorted(p.name for p in fake_downloads.iterdir()) == before
    assert "Nothing was moved" in capsys.readouterr().out


def test_ctrl_c_during_a_run_points_to_undo(fake_downloads, rules_file, capsys, monkeypatch):
    def interrupted(*args):
        raise KeyboardInterrupt
    monkeypatch.setattr("tidy.cli.run_plan", interrupted)
    assert main(["run", str(fake_downloads), "--rules", str(rules_file), "--yes"]) == 130
    assert "tidy undo" in capsys.readouterr().err


# --- Demo folder ---

def test_demo_folder_is_created_with_duplicates(tmp_path):
    folder = tmp_path / "demo"
    assert demo.make_demo_folder(folder) == len(demo.DEMO_FILES)
    assert (folder / "Resume (1).pdf").read_text() == (folder / "Resume.pdf").read_text()


def test_demo_refuses_a_folder_that_has_files(tmp_path):
    (tmp_path / "important.txt").write_text("real work")
    with pytest.raises(FileExistsError):
        demo.make_demo_folder(tmp_path)
    assert (tmp_path / "important.txt").read_text() == "real work"


def test_demo_end_to_end_plan_run_undo(tmp_path):
    """The whole story on the demo folder: run, then undo puts every file back."""
    folder = tmp_path / "demo"
    demo.make_demo_folder(folder)
    before = sorted(p.name for p in folder.iterdir())
    example = Path(__file__).resolve().parent.parent / "example-rules.yaml"

    assert main(["run", str(folder), "--rules", str(example), "--yes"]) == 0
    assert (folder / "_to_delete" / "duplicates" / "Resume (1).pdf").exists()

    assert main(["undo", str(folder), "--yes"]) == 0
    top_level_files = sorted(p.name for p in folder.iterdir() if p.is_file())
    assert top_level_files == before
