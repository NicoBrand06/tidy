from tidy.cli import main


def test_plan_command_prints_preview(fake_downloads, rules_file, capsys):
    assert main(["plan", str(fake_downloads), "--rules", str(rules_file)]) == 0
    out = capsys.readouterr().out
    assert "Nothing will be moved" in out
    assert "Career/  (2 files)" in out
    assert out.index("Images/") < out.index("Misc/")  # unmatched files listed last
    assert "Total: 6 files would go into 5 folders." in out


def test_bad_rules_file_returns_error_code(fake_downloads, tmp_path, capsys):
    assert main(["plan", str(fake_downloads), "--rules", str(tmp_path / "missing.yaml")]) == 2
    assert "not found" in capsys.readouterr().err
