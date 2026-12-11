"""The arrow-key menu and correcting a plan. No real Terminal needed."""

from pathlib import Path

import pytest

from tidy.menu import CANCEL, DOWN, ENTER, UP, Menu, choose_by_number, run_menu
from tidy.planner import DUPLICATES_DEST, Plan, change_destination


# --- Arrow keys ---

def test_down_down_enter_picks_the_third():
    assert run_menu(["a", "b", "c"], iter([DOWN, DOWN, ENTER])) == 2


def test_up_from_the_top_wraps_to_the_bottom():
    assert run_menu(["a", "b", "c"], iter([UP, ENTER])) == 2
    assert run_menu(["a", "b", "c"], iter([DOWN, DOWN, DOWN, ENTER])) == 0


def test_q_or_esc_backs_out():
    assert run_menu(["a", "b"], iter([DOWN, CANCEL])) is None


def test_highlight_marks_the_current_option():
    menu = Menu(3)
    menu.press(DOWN)
    assert menu.rows(["a", "b", "c"]) == ["   a", " › b", "   c"]


def test_long_lists_scroll_to_keep_the_highlight_visible():
    options = [f"file {n}" for n in range(25)]
    menu = Menu(len(options), visible=10)
    for _ in range(12):
        menu.press(DOWN)
    rows = menu.rows(options)
    assert " › file 12" in rows
    assert rows[-1] == "   (3 more above, 12 more below)"
    menu.press(UP)  # wrap check not needed; just moving back stays visible
    assert " › file 11" in menu.rows(options)


# --- Numbered fallback (when arrow keys can't work) ---

def keyboard(*replies):
    queue = list(replies)
    return lambda question: queue.pop(0)


def test_numbered_fallback(capsys):
    assert choose_by_number("Pick", ["a", "b", "c"], keyboard("2")) == 1
    assert choose_by_number("Pick", ["a", "b"], keyboard("")) == 0  # Enter = first
    assert choose_by_number("Pick", ["a", "b"], keyboard("9", "x", "2")) == 1
    assert choose_by_number("Pick", ["a", "b"], keyboard("q")) is None


# --- Correcting a plan ---

@pytest.fixture
def plan():
    plan = Plan()
    plan["Documents"] = [Path("notes.txt"), Path("essay.pdf")]
    plan["Misc"] = [Path("weird.xyz")]
    plan[DUPLICATES_DEST] = [Path("essay (1).pdf")]
    plan.duplicates = {Path("essay (1).pdf"): Path("essay.pdf")}
    return plan


def test_send_a_file_somewhere_else(plan):
    change_destination(plan, Path("weird.xyz"), "Documents")
    assert Path("weird.xyz") in plan["Documents"]
    assert "Misc" not in plan  # no empty folders left in the plan


def test_leave_a_file_where_it_is(plan):
    change_destination(plan, Path("notes.txt"), None)
    assert plan.total() == 3


def test_a_rescued_duplicate_becomes_a_regular_file(plan):
    change_destination(plan, Path("essay (1).pdf"), "Documents")
    assert Path("essay (1).pdf") not in plan.duplicates


def test_only_real_duplicates_can_go_to_duplicates(plan):
    with pytest.raises(ValueError):
        change_destination(plan, Path("notes.txt"), DUPLICATES_DEST)
    assert Path("notes.txt") in plan["Documents"]  # plan unchanged
