import json

from tidy.cli import main
from tidy.mover import run_plan
from tidy.planner import build_plan
from tidy.rules import load_rules
from tidy.undo import find_last_run, undo_run


def snapshot(folder):
    """{relative path: contents} for every file, ignoring Tidy's .tidy/ logs."""
    return {
        str(p.relative_to(folder)): p.read_text()
        for p in folder.rglob("*")
        if p.is_file() and ".tidy" not in p.parts
    }


def do_run(folder, rules_file):
    return run_plan(folder, build_plan(folder, load_rules(rules_file)))


def test_run_then_undo_restores_everything(fake_downloads, rules_file):
    before = snapshot(fake_downloads)
    result = do_run(fake_downloads, rules_file)
    assert snapshot(fake_downloads) != before

    undone = undo_run(fake_downloads, result.log_path)

    assert snapshot(fake_downloads) == before
    assert len(undone.restored) == 6 and undone.skipped == []


def test_undo_never_overwrites_a_new_file(fake_downloads, rules_file):
    result = do_run(fake_downloads, rules_file)
    # A new download with the same name arrives where the old one used to be.
    (fake_downloads / "random.xyz").write_text("brand new download")

    undone = undo_run(fake_downloads, result.log_path)

    assert (fake_downloads / "random.xyz").read_text() == "brand new download"
    assert (fake_downloads / "Misc" / "random.xyz").exists()  # old one stays put
    assert [s["file"] for s in undone.skipped] == ["Misc/random.xyz"]


def test_undo_reports_files_that_were_moved_since(fake_downloads, rules_file):
    result = do_run(fake_downloads, rules_file)
    (fake_downloads / "Misc" / "random.xyz").rename(fake_downloads / "renamed.xyz")

    undone = undo_run(fake_downloads, result.log_path)

    assert "no longer there" in undone.skipped[0]["reason"]
    assert (fake_downloads / "renamed.xyz").exists()


def test_undo_keeps_the_log_and_records_itself(fake_downloads, rules_file):
    result = do_run(fake_downloads, rules_file)
    undo_run(fake_downloads, result.log_path)
    log = json.loads(result.log_path.read_text())
    assert len(log["moved"]) == 6               # original record kept
    assert len(log["undone"]["restored"]) == 6  # undo recorded


def test_each_undo_steps_back_one_run(fake_downloads, rules_file):
    first = do_run(fake_downloads, rules_file)
    (fake_downloads / "later.pdf").write_text("arrived after the first run")
    second = do_run(fake_downloads, rules_file)

    assert find_last_run(fake_downloads) == second.log_path
    undo_run(fake_downloads, second.log_path)
    assert (fake_downloads / "later.pdf").exists()
    assert find_last_run(fake_downloads) == first.log_path
    undo_run(fake_downloads, first.log_path)
    assert find_last_run(fake_downloads) is None


def test_undo_command_asks_first(fake_downloads, rules_file, capsys):
    do_run(fake_downloads, rules_file)
    after_run = snapshot(fake_downloads)

    assert main(["undo", str(fake_downloads)], ask=lambda q: "n") == 1
    assert snapshot(fake_downloads) == after_run

    assert main(["undo", str(fake_downloads)], ask=lambda q: "y") == 0
    assert "Put back 6 files." in capsys.readouterr().out


def test_undo_with_no_runs_says_so(fake_downloads, capsys):
    assert main(["undo", str(fake_downloads), "--yes"]) == 0
    assert "Nothing to undo" in capsys.readouterr().out
