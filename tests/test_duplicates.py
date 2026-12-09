import os
import re
from pathlib import Path

from tidy.cli import main
from tidy.duplicates import find_duplicates
from tidy.mover import run_plan
from tidy.planner import build_plan
from tidy.rules import load_rules
from tidy.undo import find_last_run, undo_run


def make(folder, name, content, age_days=0):
    """Create a file; age_days makes it look older (smaller modification time)."""
    path = folder / name
    path.write_text(content)
    if age_days:
        old = path.stat().st_mtime - age_days * 86400
        os.utime(path, (old, old))
    return path


def snapshot(folder):
    return {
        str(p.relative_to(folder)): p.read_text()
        for p in folder.rglob("*")
        if p.is_file() and p.relative_to(folder).parts[0] not in (".tidy", "_to_delete")
    }


# --- Deciding what's a duplicate and which copy to keep ---

def test_same_contents_are_duplicates_whatever_the_name(tmp_path):
    a = make(tmp_path, "Resume.pdf", "same")
    b = make(tmp_path, "Resume (1).pdf", "same")
    c = make(tmp_path, "totally different name.pdf", "same")
    make(tmp_path, "Other.pdf", "different")
    assert find_duplicates(sorted(tmp_path.iterdir())) == {b: a, c: a}


def test_same_name_style_but_different_contents_are_not_duplicates(tmp_path):
    make(tmp_path, "Notes.pdf", "version one")
    make(tmp_path, "Notes (1).pdf", "version two")  # same size, different bytes
    assert find_duplicates(sorted(tmp_path.iterdir())) == {}


def test_clean_name_is_kept_even_if_newer(tmp_path):
    messy = make(tmp_path, "Resume (2).pdf", "same", age_days=10)
    clean = make(tmp_path, "Resume.pdf", "same")
    assert find_duplicates([messy, clean]) == {messy: clean}


def test_macos_style_copy_markers_count_as_messy(tmp_path):
    clean = make(tmp_path, "Glossary.pdf", "same")
    for name in ["Glossary 2.pdf", "Glossary copy.pdf", "Glossary copy 3.pdf"]:
        make(tmp_path, name, "same", age_days=5)
    dupes = find_duplicates(sorted(tmp_path.iterdir()))
    assert set(dupes.values()) == {clean} and len(dupes) == 3


def test_when_both_names_are_clean_the_older_one_is_kept(tmp_path):
    old = make(tmp_path, "Syllabus.pdf", "same", age_days=30)
    new = make(tmp_path, "ITP Syllabus.pdf", "same")
    assert find_duplicates([new, old]) == {new: old}


# --- Running: extra copies are moved, documented, and undoable ---

def setup_dupes(fake_downloads):
    make(fake_downloads, "Resume.pdf", "my resume")
    make(fake_downloads, "Resume (1).pdf", "my resume")


def test_plan_shows_duplicates_before_anything_moves(fake_downloads, rules_file, capsys):
    setup_dupes(fake_downloads)
    main(["plan", str(fake_downloads), "--rules", str(rules_file)])
    out = capsys.readouterr().out
    assert "_to_delete/duplicates/" in out
    assert "Resume (1).pdf  (exact copy of Resume.pdf)" in out
    assert "never deleted" in out


def test_run_moves_the_extra_copy_and_keeps_the_original(fake_downloads, rules_file):
    setup_dupes(fake_downloads)
    run_plan(fake_downloads, build_plan(fake_downloads, load_rules(rules_file)))
    assert (fake_downloads / "Career" / "Resume.pdf").read_text() == "my resume"
    assert (fake_downloads / "_to_delete" / "duplicates" / "Resume (1).pdf").read_text() == "my resume"


def test_duplicate_moves_are_logged_with_what_they_copy(fake_downloads, rules_file):
    setup_dupes(fake_downloads)
    result = run_plan(fake_downloads, build_plan(fake_downloads, load_rules(rules_file)))
    entry = next(m for m in result.moved if "duplicate_of" in m)
    assert entry == {
        "from": "Resume (1).pdf",
        "to": "_to_delete/duplicates/Resume (1).pdf",
        "duplicate_of": "Career/Resume.pdf",
    }


def test_duplicates_are_documented_in_plain_english(fake_downloads, rules_file):
    setup_dupes(fake_downloads)
    run_plan(fake_downloads, build_plan(fake_downloads, load_rules(rules_file)))
    text_log = (fake_downloads / "_to_delete" / "duplicates" / "DUPLICATES-LOG.txt").read_text()
    assert "'Resume (1).pdf'" in text_log and "'Career/Resume.pdf'" in text_log
    assert "Nothing was deleted" in text_log
    readme = (fake_downloads / "_to_delete" / "README.txt").read_text()
    assert "NEVER deletes" in readme


def test_readme_is_never_overwritten(fake_downloads, rules_file):
    setup_dupes(fake_downloads)
    (fake_downloads / "_to_delete").mkdir()
    (fake_downloads / "_to_delete" / "README.txt").write_text("my own notes")
    run_plan(fake_downloads, build_plan(fake_downloads, load_rules(rules_file)))
    assert (fake_downloads / "_to_delete" / "README.txt").read_text() == "my own notes"


def test_failsafe_skips_a_copy_that_changed_after_planning(fake_downloads, rules_file):
    setup_dupes(fake_downloads)
    plan = build_plan(fake_downloads, load_rules(rules_file))
    (fake_downloads / "Resume (1).pdf").write_text("edited after the plan")  # no longer a copy

    result = run_plan(fake_downloads, plan)

    assert (fake_downloads / "Resume (1).pdf").read_text() == "edited after the plan"
    assert any("re-confirm" in s["reason"] for s in result.skipped)


def test_failsafe_skips_if_the_kept_copy_is_gone(fake_downloads, rules_file):
    setup_dupes(fake_downloads)
    plan = build_plan(fake_downloads, load_rules(rules_file))
    # The original vanishes between plan and run (e.g. the user moved it).
    (fake_downloads / "Resume.pdf").rename(fake_downloads / "Old Stuff" / "Resume.pdf")

    run_plan(fake_downloads, plan)

    assert (fake_downloads / "Resume (1).pdf").exists()  # the only copy left stays put


def test_undo_brings_duplicates_back(fake_downloads, rules_file):
    setup_dupes(fake_downloads)
    before = snapshot(fake_downloads)
    run_plan(fake_downloads, build_plan(fake_downloads, load_rules(rules_file)))
    undo_run(fake_downloads, find_last_run(fake_downloads))
    assert snapshot(fake_downloads) == before
    text_log = (fake_downloads / "_to_delete" / "duplicates" / "DUPLICATES-LOG.txt").read_text()
    assert "Undo: put 'Resume (1).pdf' back" in text_log


def test_no_file_is_ever_lost(fake_downloads, rules_file):
    setup_dupes(fake_downloads)
    make(fake_downloads, "Resume copy.pdf", "my resume")
    count = lambda: sum(1 for p in fake_downloads.rglob("*") if p.is_file() and ".tidy" not in p.parts)
    before = count()
    run_plan(fake_downloads, build_plan(fake_downloads, load_rules(rules_file)))
    # +2 for Tidy's own README.txt and DUPLICATES-LOG.txt; every original file still exists.
    assert count() == before + 2


def test_tidy_has_no_code_that_deletes_files():
    """Failsafe: scan Tidy's source for any call that deletes or overwrites-by-replace."""
    forbidden = re.compile(r"\.unlink\(|os\.remove|os\.unlink|rmtree|\.rmdir\(|os\.rmdir|os\.replace|\.replace\(")
    source_dir = Path(__file__).resolve().parent.parent / "tidy"
    offenders = [
        f"{path.name}:{number}"
        for path in source_dir.glob("*.py")
        for number, line in enumerate(path.read_text().splitlines(), start=1)
        if forbidden.search(line)
    ]
    assert offenders == []
