import pytest

from tidy.rules import RulesError, find_rules_file, load_rules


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


def test_rules_file_choice_prefers_personal_over_example(tmp_path):
    (tmp_path / "example-rules.yaml").write_text("rules: []")
    assert find_rules_file(None, tmp_path).name == "example-rules.yaml"
    (tmp_path / "rules.yaml").write_text("rules: []")
    assert find_rules_file(None, tmp_path).name == "rules.yaml"
    assert find_rules_file("custom.yaml", tmp_path).name == "custom.yaml"
