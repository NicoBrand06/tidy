import json

import pytest

from tidy.cli import main
from tidy.mover import run_plan
from tidy.planner import build_plan
from tidy.rules import RulesError, load_rules


def all_files(folder):
    """Every file under folder (relative paths), ignoring Tidy's own .tidy/ logs."""
    return sorted(
        str(p.relative_to(folder)) for p in folder.rglob("*")
        if p.is_file() and ".tidy" not in p.parts
    )


def test_run_moves_files_into_their_folders(fake_downloads, rules_file):
    run_plan(fake_downloads, build_plan(fake_downloads, load_rules(rules_file)))
    assert (fake_downloads / "School" / "Lecture 3 Notes.pdf").exists()
    assert (fake_downloads / "Career" / "NicoBrand_RESUME_v4.docx").exists()
    assert (fake_downloads / "_to_delete" / "installers" / "installer.dmg").exists()
    assert (fake_downloads / "Misc" / "random.xyz").exists()
    assert not (fake_downloads / "Lecture 3 Notes.pdf").exists()


def test_run_never_loses_a_file(fake_downloads, rules_file):
    before = len(all_files(fake_downloads))
    run_plan(fake_downloads, build_plan(fake_downloads, load_rules(rules_file)))
    assert len(all_files(fake_downloads)) == before


def test_run_skips_instead_of_overwriting(fake_downloads, rules_file):
    (fake_downloads / "School").mkdir()
    existing = fake_downloads / "School" / "Lecture 3 Notes.pdf"
    existing.write_text("the copy already in School")

    result = run_plan(fake_downloads, build_plan(fake_downloads, load_rules(rules_file)))

    assert existing.read_text() == "the copy already in School"   # untouched
    assert (fake_downloads / "Lecture 3 Notes.pdf").exists()       # left where it was
    assert [s["file"] for s in result.skipped] == ["Lecture 3 Notes.pdf"]


def test_log_records_exactly_what_moved(fake_downloads, rules_file):
    result = run_plan(fake_downloads, build_plan(fake_downloads, load_rules(rules_file)))
    log = json.loads(result.log_path.read_text())
    assert log["moved"] == result.moved
    assert len(log["moved"]) == 6
    for move in log["moved"]:
        assert (fake_downloads / move["to"]).exists()
        assert not (fake_downloads / move["from"]).exists()


def test_logs_and_old_prototype_log_are_never_planned(fake_downloads, rules_file):
    (fake_downloads / "_organize_log.json").write_text("{}")
    rules = load_rules(rules_file)
    run_plan(fake_downloads, build_plan(fake_downloads, rules))
    # Second plan: the .tidy/ folder and the prototype log must not show up.
    assert build_plan(fake_downloads, rules) == {}
    assert (fake_downloads / "_organize_log.json").exists()


def test_answering_no_moves_nothing(fake_downloads, rules_file, capsys):
    before = all_files(fake_downloads)
    code = main(["run", str(fake_downloads), "--rules", str(rules_file)], ask=lambda prompt: "n")
    assert code == 1
    assert all_files(fake_downloads) == before
    assert "Nothing was moved" in capsys.readouterr().out


def test_answering_yes_moves_and_reports(fake_downloads, rules_file, capsys):
    code = main(["run", str(fake_downloads), "--rules", str(rules_file)], ask=lambda prompt: "y")
    assert code == 0
    out = capsys.readouterr().out
    assert "Moved 6 files." in out
    assert "Log saved to" in out


@pytest.mark.parametrize("dest", ["../outside", "/Users/someone", "a/../../b", "  "])
def test_destinations_must_stay_inside_the_folder(tmp_path, dest):
    bad = tmp_path / "rules.yaml"
    bad.write_text(f"rules:\n  - match: 'x'\n    dest: '{dest}'\n")
    with pytest.raises(RulesError, match="inside"):
        load_rules(bad)


def test_two_runs_in_the_same_second_keep_both_logs(fake_downloads, rules_file):
    rules = load_rules(rules_file)
    first = run_plan(fake_downloads, build_plan(fake_downloads, rules))
    (fake_downloads / "new.pdf").write_text("arrived later")
    second = run_plan(fake_downloads, build_plan(fake_downloads, rules))
    assert first.log_path != second.log_path
    assert first.log_path.exists() and second.log_path.exists()


def test_file_that_vanished_after_planning_is_skipped_not_a_crash(fake_downloads, rules_file):
    plan = build_plan(fake_downloads, load_rules(rules_file))
    (fake_downloads / "random.xyz").rename(fake_downloads / "Old Stuff" / "random.xyz")
    result = run_plan(fake_downloads, plan)
    assert any(s["file"] == "random.xyz" and "no longer there" in s["reason"] for s in result.skipped)
    assert len(result.moved) == 5
