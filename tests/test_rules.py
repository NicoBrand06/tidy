import pytest

from tidy.rules import EXAMPLE_RULES, RulesError, find_rules_file, load_rules, make_personal_rules


def test_first_matching_rule_wins(rules_file):
    rules = load_rules(rules_file)
    # Matches both 'cover letter' (Career) and '.pdf' (Documents); Career comes first.
    assert rules.destination_for("Cover Letter - Intern.pdf") == "Career"


def test_matching_ignores_case(rules_file):
    rules = load_rules(rules_file)
    assert rules.destination_for("MY_RESUME.DOCX") == "Career"
    assert rules.destination_for("photo.JPG") == "Images"


def test_unmatched_files_go_to_fallback(rules_file):
    assert load_rules(rules_file).destination_for("random.xyz") == "Misc"


def test_skip_supports_wildcards(rules_file):
    rules = load_rules(rules_file)
    assert rules.should_skip("Zoom.app")
    assert rules.should_skip(".DS_Store")
    assert not rules.should_skip("notes.pdf")


def test_missing_rules_file_gives_clear_error(tmp_path):
    with pytest.raises(RulesError, match="not found"):
        load_rules(tmp_path / "nope.yaml")


def test_rule_without_dest_names_the_rule(tmp_path):
    bad = tmp_path / "rules.yaml"
    bad.write_text("rules:\n  - match: 'ok'\n    dest: A\n  - match: 'oops'\n")
    with pytest.raises(RulesError, match="rule 2"):
        load_rules(bad)


def test_bad_regex_gives_clear_error(tmp_path):
    bad = tmp_path / "rules.yaml"
    bad.write_text("rules:\n  - match: '(unclosed'\n    dest: A\n")
    with pytest.raises(RulesError, match="bad pattern"):
        load_rules(bad)


def test_rules_file_choice_most_specific_first(tmp_path, tidy_home):
    work = tmp_path / "work"
    work.mkdir()
    # Nothing of your own yet: the example rules that ship with Tidy.
    assert find_rules_file(None, work) == EXAMPLE_RULES
    # Your personal rules beat the example.
    (tidy_home / "rules.yaml").write_text("rules: []")
    assert find_rules_file(None, work) == tidy_home / "rules.yaml"
    # rules.yaml in the current folder beats personal rules (for development).
    (work / "rules.yaml").write_text("rules: []")
    assert find_rules_file(None, work) == work / "rules.yaml"
    # --rules beats everything.
    assert find_rules_file("custom.yaml", work).name == "custom.yaml"


def test_example_rules_ship_with_tidy_and_load():
    rules = load_rules(EXAMPLE_RULES)
    assert rules.fallback == "Misc" and rules.rules


def test_make_personal_rules_copies_the_example_once(tidy_home):
    path, created = make_personal_rules()
    assert created and path == tidy_home / "rules.yaml"
    assert path.read_text() == EXAMPLE_RULES.read_text()


def test_make_personal_rules_never_overwrites(tidy_home):
    mine = tidy_home / "rules.yaml"
    mine.write_text("rules: []  # my own edits")
    path, created = make_personal_rules()
    assert not created
    assert mine.read_text() == "rules: []  # my own edits"
