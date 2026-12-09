"""Load a YAML rules file and decide where each file belongs.

A rules file looks like this:

    rules:
      - match: '(resume|cover.?letter)'   # regex, checked against the file name
        dest: Career/Resumes              # folder it should go into
    fallback: Misc                        # where unmatched files go
    skip: ['.DS_Store', '*.app']          # names to leave alone (wildcards allowed)
"""

import fnmatch
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

try:
    import yaml
except ImportError:  # handled with a friendly message in load_rules()
    yaml = None


class RulesError(Exception):
    """The rules file is missing or written incorrectly."""


@dataclass
class Rule:
    pattern: re.Pattern
    dest: str


@dataclass
class RuleSet:
    rules: List[Rule]
    fallback: str = "Misc"
    skip: List[str] = field(default_factory=list)

    def should_skip(self, name: str) -> bool:
        """True if the file name matches any `skip` pattern, like '*.app'."""
        return any(fnmatch.fnmatch(name, pattern) for pattern in self.skip)

    def destination_for(self, name: str) -> str:
        """Return the folder for this file name. The first matching rule wins."""
        for rule in self.rules:
            if rule.pattern.search(name):
                return rule.dest
        return self.fallback


def check_dest(dest: str, where: str) -> None:
    """Destinations must stay inside the folder being tidied: no '/Users/...' or '../'."""
    path = Path(dest)
    if not dest.strip() or path.is_absolute() or ".." in path.parts:
        raise RulesError(f"{where} has destination {dest!r}; it must be a folder inside the one being tidied")


def load_rules(path) -> RuleSet:
    """Read a rules file and check it, so mistakes show up as clear messages."""
    if yaml is None:
        raise RulesError(
            "PyYAML isn't installed in this Terminal window.\n"
            "Turn on Tidy's Python space with: source .venv/bin/activate\n"
            "(first time? run: pip install -r requirements.txt)"
        )
    try:
        path = Path(path)
        data = yaml.safe_load(path.read_text())
    except FileNotFoundError:
        raise RulesError(f"rules file not found: {path}")
    except yaml.YAMLError as error:
        raise RulesError(f"{path} is not valid YAML: {error}")

    if data is None:
        raise RulesError(f"{path} is empty; start from example-rules.yaml")
    if not isinstance(data, dict) or not isinstance(data.get("rules"), list):
        raise RulesError(f"{path} needs a 'rules:' list at the top")

    rules = []
    for number, entry in enumerate(data["rules"], start=1):
        if not isinstance(entry, dict) or "match" not in entry or "dest" not in entry:
            raise RulesError(f"{path.name}: rule {number} needs both 'match' and 'dest'")
        try:
            pattern = re.compile(str(entry["match"]), re.IGNORECASE)
        except re.error as error:
            raise RulesError(f"{path.name}: rule {number} has a bad pattern {entry['match']!r}: {error}")
        dest = str(entry["dest"])
        check_dest(dest, f"{path.name}: rule {number}")
        rules.append(Rule(pattern=pattern, dest=dest))

    fallback = str(data.get("fallback", "Misc"))
    check_dest(fallback, f"{path.name}: fallback")
    return RuleSet(
        rules=rules,
        fallback=fallback,
        skip=[str(item) for item in data.get("skip", [])],
    )


def find_rules_file(given: Optional[str], cwd: Path) -> Path:
    """Pick which rules file to use: --rules, then rules.yaml, then the example."""
    if given:
        return Path(given).expanduser()
    for name in ("rules.yaml", "example-rules.yaml"):
        candidate = cwd / name
        if candidate.exists():
            return candidate
    raise RulesError(
        f"no rules file found in {cwd}.\n"
        "Run Tidy from its project folder (cd ~/Documents/GitHub/tidy), or pass --rules FILE."
    )
