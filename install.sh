#!/usr/bin/env bash
# Tidy installer. Paste this into Terminal:
#
#   curl -fsSL https://raw.githubusercontent.com/NicoBrand06/tidy/main/install.sh | bash
#
# What it does (and nothing else):
#   1. Checks you have Python 3.9 or newer.
#   2. Makes a private Python space in ~/.tidy/venv and installs Tidy into it.
#   3. Adds a `tidy` command in ~/.local/bin (never replaces anything already there).
#   4. Makes sure ~/.local/bin is on your PATH (only ever ADDS one line to your shell's
#      startup file, and only if it isn't there already).
#   5. Offers to start Tidy right away.
#
# It deletes nothing and overwrites none of your files. Running it again updates Tidy.
#
# Settings for testing (you don't need these):
#   TIDY_SOURCE  what pip installs (default: the main branch on GitHub)
#   TIDY_HOME    where Tidy lives (default: ~/.tidy)
#   TIDY_BIN     where the `tidy` command goes (default: ~/.local/bin)

# Everything is inside main(), which runs on the last line. If the download is cut
# off halfway, bash never reaches that line, so a half-script can't run.
main() {
  set -euo pipefail

  local source="${TIDY_SOURCE:-https://github.com/NicoBrand06/tidy/archive/refs/heads/main.tar.gz}"
  local home="${TIDY_HOME:-$HOME/.tidy}"
  local bin="${TIDY_BIN:-$HOME/.local/bin}"
  local venv="$home/venv"
  local command="$bin/tidy"

  say "Installing Tidy..."

  # 1. Python 3.9+
  local python
  python="$(find_python)" || {
    say ""
    say "Tidy needs Python 3.9 or newer, and I couldn't find it."
    if [ "$(uname)" = "Darwin" ]; then
      say "On a Mac: if a window popped up asking to install developer tools, click Install."
      say "Otherwise run:  xcode-select --install"
      say "When that finishes, paste the Tidy install command again."
    else
      say "Install Python 3 from https://www.python.org/downloads/ then paste the command again."
    fi
    exit 1
  }
  say "  Found $("$python" --version 2>&1)"

  # 2. A private Python space, so nothing touches your system Python.
  mkdir -p "$home"
  if [ ! -x "$venv/bin/python" ]; then
    "$python" -m venv "$venv"
  fi
  "$venv/bin/python" -m pip install --quiet --disable-pip-version-check --upgrade pip
  "$venv/bin/python" -m pip install --quiet --disable-pip-version-check --upgrade "$source"
  say "  Installed Tidy into $venv"

  # 3. The `tidy` command. Only ever a link to our own copy.
  mkdir -p "$bin"
  if [ -L "$command" ] && [ "$(readlink "$command")" = "$venv/bin/tidy" ]; then
    : # already set up by an earlier install
  elif [ -e "$command" ] || [ -L "$command" ]; then
    say ""
    say "Something else is already called $command, so I left it alone."
    say "Tidy is installed; you can run it as:  $venv/bin/tidy"
    exit 1
  else
    ln -s "$venv/bin/tidy" "$command"
  fi
  say "  Added the tidy command: $command"

  # 4. PATH, so typing `tidy` works in new Terminal windows.
  local needs_new_window=no
  case ":$PATH:" in
    *":$bin:"*) ;;
    *)
      local profile
      profile="$(shell_profile)"
      local line="export PATH=\"$bin:\$PATH\"  # added by the Tidy installer"
      if ! grep -qsF "$line" "$profile"; then
        printf '\n%s\n' "$line" >> "$profile"   # >> only ever appends
        say "  Added $bin to your PATH in $profile"
      fi
      needs_new_window=yes
      ;;
  esac

  say ""
  say "Tidy is installed."
  if [ "$needs_new_window" = yes ]; then
    say "Open a new Terminal window, then type:  tidy"
  else
    say "Type  tidy  any time to tidy a folder."
  fi

  # 5. Offer to start now. The script itself arrives through a pipe, so questions
  # are read from the keyboard (/dev/tty) instead.
  if { : < /dev/tty; } 2>/dev/null; then
    local answer=""
    printf "\nTry Tidy now? (y/n) " > /dev/tty
    read -r answer < /dev/tty || answer=""
    case "$answer" in
      y|Y|yes|YES|Yes)
        echo
        "$command" < /dev/tty || true
        ;;
    esac
  fi
}

say() { printf '%s\n' "$*"; }

# Prints the first Python that is 3.9 or newer.
find_python() {
  local candidate
  for candidate in python3 python; do
    if command -v "$candidate" > /dev/null 2>&1 &&
       "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' > /dev/null 2>&1; then
      command -v "$candidate"
      return 0
    fi
  done
  return 1
}

# The startup file your shell reads when a new Terminal window opens.
shell_profile() {
  case "$(basename "${SHELL:-}")" in
    zsh)  printf '%s\n' "$HOME/.zshrc" ;;
    bash) if [ "$(uname)" = "Darwin" ]; then printf '%s\n' "$HOME/.bash_profile"
          else printf '%s\n' "$HOME/.bashrc"; fi ;;
    *)    printf '%s\n' "$HOME/.profile" ;;
  esac
}

main "$@"
