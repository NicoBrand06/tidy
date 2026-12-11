"""Lets you run Tidy with `python3 -m tidy` (the same as the `tidy` command)."""

from tidy.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
