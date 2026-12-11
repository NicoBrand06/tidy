"""Shared test helpers. Every test uses a fake folder in a temp directory, never real files."""

import pytest


@pytest.fixture(autouse=True)
def tidy_home(tmp_path, monkeypatch):
    """Point Tidy's settings folder (normally ~/.tidy) at a temp folder for every test."""
    home = tmp_path / "tidy-home"
    home.mkdir()
    monkeypatch.setenv("TIDY_HOME", str(home))
    return home


@pytest.fixture
def fake_downloads(tmp_path):
    """A small, messy, fake Downloads folder."""
    folder = tmp_path / "Downloads"
    folder.mkdir()
    names = [
        "Lecture 3 Notes.pdf",
        "NicoBrand_RESUME_v4.docx",
        "Cover Letter - Intern.pdf",
        "screenshot.PNG",
        "installer.dmg",
        "random.xyz",
        ".DS_Store",
    ]
    for name in names:
        (folder / name).write_text("fake content for " + name)
    (folder / "Old Stuff").mkdir()  # a subfolder: should be left alone
    (folder / "Zoom.app").mkdir()   # a Mac app (really a folder): skipped
    return folder


@pytest.fixture
def rules_file(tmp_path):
    path = tmp_path / "rules.yaml"
    path.write_text(
        """
rules:
  - match: '\\.(dmg|pkg)$'
    dest: _to_delete/installers
  - match: 'lecture'
    dest: School
  - match: '(resume|cover.?letter)'
    dest: Career
  - match: '\\.pdf$'
    dest: Documents
  - match: '\\.(png|jpe?g)$'
    dest: Images
fallback: Misc
skip: ['.DS_Store', '*.app']
"""
    )
    return path
