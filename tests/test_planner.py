from tidy.planner import build_plan
from tidy.rules import load_rules


def names(plan):
    """Turn a plan into {dest: [file names]} so it's easy to compare."""
    return {dest: [f.name for f in files] for dest, files in plan.items()}


def test_plan_groups_files_by_destination(fake_downloads, rules_file):
    plan = build_plan(fake_downloads, load_rules(rules_file))
    assert names(plan) == {
        "_to_delete/installers": ["installer.dmg"],
        "School": ["Lecture 3 Notes.pdf"],
        "Career": ["Cover Letter - Intern.pdf", "NicoBrand_RESUME_v4.docx"],
        "Images": ["screenshot.PNG"],
        "Misc": ["random.xyz"],
    }


def test_plan_leaves_out_hidden_files_subfolders_and_skips(fake_downloads, rules_file):
    planned = [f.name for files in build_plan(fake_downloads, load_rules(rules_file)).values() for f in files]
    assert ".DS_Store" not in planned
    assert "Old Stuff" not in planned
    assert "Zoom.app" not in planned


def test_plan_never_changes_the_folder(fake_downloads, rules_file):
    before = sorted(p.name for p in fake_downloads.iterdir())
    build_plan(fake_downloads, load_rules(rules_file))
    assert sorted(p.name for p in fake_downloads.iterdir()) == before


def test_empty_folder_gives_empty_plan(tmp_path, rules_file):
    empty = tmp_path / "empty"
    empty.mkdir()
    assert build_plan(empty, load_rules(rules_file)) == {}
