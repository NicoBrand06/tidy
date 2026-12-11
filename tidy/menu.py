"""Pick from a list with the arrow keys, right in Terminal.

    choice = choose("Which folder?", ["Downloads", "Desktop"])   # 0, 1, or None

Standard library only. The key handling (`press`) is separate from the screen
drawing, so it can be tested without a real Terminal. When arrow keys can't work
(tests, a pipe, Windows), `choose` falls back to a numbered list you type into.
"""

import os
import sys
from typing import Callable, Iterator, List, Optional

try:  # termios and tty exist on Mac and Linux, not on Windows.
    import select
    import termios
    import tty
except ImportError:
    termios = None

UP, DOWN, ENTER, CANCEL = "up", "down", "enter", "cancel"
VISIBLE = 10  # long lists scroll, showing this many rows at a time


class Menu:
    """Where the highlight is, and which slice of a long list is on screen."""

    def __init__(self, count: int, visible: int = VISIBLE):
        self.count = count
        self.visible = min(visible, count)
        self.index = 0
        self.top = 0  # first row shown

    def press(self, key: str) -> None:
        """Move the highlight. Up from the top wraps to the bottom, and back."""
        if key == UP:
            self.index = (self.index - 1) % self.count
        elif key == DOWN:
            self.index = (self.index + 1) % self.count
        # Scroll so the highlight is always on screen.
        if self.index < self.top:
            self.top = self.index
        elif self.index >= self.top + self.visible:
            self.top = self.index - self.visible + 1

    def rows(self, options: List[str]) -> List[str]:
        """The lines to draw: '›' marks the highlighted option."""
        lines = []
        for i in range(self.top, self.top + self.visible):
            marker = " › " if i == self.index else "   "
            lines.append(marker + options[i])
        hidden_above, hidden_below = self.top, self.count - self.top - self.visible
        if hidden_above or hidden_below:
            lines.append(f"   ({hidden_above} more above, {hidden_below} more below)")
        return lines


def run_menu(options: List[str], keys: Iterator[str],
             draw: Callable[[List[str]], None] = lambda rows: None) -> Optional[int]:
    """Feed key presses to a menu until Enter (returns the index) or cancel (None)."""
    menu = Menu(len(options))
    draw(menu.rows(options))
    for key in keys:
        if key == ENTER:
            return menu.index
        if key == CANCEL:
            return None
        menu.press(key)
        draw(menu.rows(options))
    return None


def arrows_work() -> bool:
    return termios is not None and sys.stdin.isatty() and sys.stdout.isatty()


def choose(title: str, options: List[str], ask=input) -> Optional[int]:
    """Show a menu and return the chosen index, or None if the person backed out."""
    if not options:
        return None
    if arrows_work():
        return _choose_with_arrows(title, options)
    return choose_by_number(title, options, ask)


def choose_by_number(title: str, options: List[str], ask=input) -> Optional[int]:
    """The fallback: a numbered list. Typing nothing picks option 1."""
    print(title)
    for number, option in enumerate(options, start=1):
        print(f"  {number}. {option}")
    while True:
        try:
            answer = ask(f"Type a number (1-{len(options)}), or q to go back: ").strip().lower()
        except EOFError:
            return None
        if answer in ("q", "quit"):
            return None
        if answer == "":
            return 0
        if answer.isdigit() and 1 <= int(answer) <= len(options):
            return int(answer) - 1
        print(f"Please type a number from 1 to {len(options)}.")


# --- The real Terminal part ---

def _choose_with_arrows(title: str, options: List[str]) -> Optional[int]:
    print(f"{title}  (↑/↓ to move, Enter to choose, q to go back)")
    drawn = [0]  # how many lines are on screen, so we can redraw over them

    def draw(rows: List[str]) -> None:
        if drawn[0]:
            sys.stdout.write(f"\033[{drawn[0]}A\033[J")  # cursor up, clear below
        sys.stdout.write("\n".join(rows) + "\n")
        sys.stdout.flush()
        drawn[0] = len(rows)

    fd = sys.stdin.fileno()
    saved = termios.tcgetattr(fd)
    sys.stdout.write("\033[?25l")  # hide the blinking cursor while choosing
    try:
        tty.setcbreak(fd)  # read each key as it's pressed; Ctrl+C still works
        return run_menu(options, _read_keys(fd), draw)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, saved)
        sys.stdout.write("\033[?25h")
        sys.stdout.flush()


def _read_keys(fd: int) -> Iterator[str]:
    """Turn raw key presses into UP / DOWN / ENTER / CANCEL."""
    while True:
        char = os.read(fd, 1)
        if char in (b"\r", b"\n"):
            yield ENTER
        elif char in (b"q", b"Q"):
            yield CANCEL
        elif char in (b"k", b"K"):
            yield UP
        elif char in (b"j", b"J"):
            yield DOWN
        elif char == b"\x1b":
            # Arrow keys send ESC [ A (up) or ESC [ B (down). ESC on its own = back out.
            ready, _, _ = select.select([fd], [], [], 0.05)
            if not ready:
                yield CANCEL
                continue
            rest = os.read(fd, 2)
            if rest in (b"[A", b"OA"):
                yield UP
            elif rest in (b"[B", b"OB"):
                yield DOWN
