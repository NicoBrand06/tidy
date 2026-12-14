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
#   5. On a Mac, adds a Tidy app to ~/Applications (or updates the one it made before).
#      Clicking it (or Cmd+Space, "Tidy") opens Tidy in your web browser: pick a
#      folder, check the plan, press Tidy up.
#   6. Offers to start Tidy right away.
#
# It deletes nothing and overwrites none of your files. Running it again updates Tidy.
#
# Settings for testing (you don't need these):
#   TIDY_SOURCE  what pip installs (default: the main branch on GitHub)
#   TIDY_HOME    where Tidy lives (default: ~/.tidy)
#   TIDY_BIN     where the `tidy` command goes (default: ~/.local/bin)
#   TIDY_APPS    where the Tidy app goes (default: ~/Applications, Mac only)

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

  # 5. A clickable Tidy app (Mac) that opens Tidy in the web browser. Made here on
  # your Mac rather than downloaded, so macOS doesn't block it as "from an
  # unidentified developer".
  local apps="${TIDY_APPS:-}"
  if [ -z "$apps" ] && [ "$(uname)" = "Darwin" ]; then
    apps="$HOME/Applications"
  fi
  local made_app=no
  if [ -n "$apps" ]; then
    make_app "$apps/Tidy.app" "$venv/bin/tidy" "$home/Tidy.command" && made_app=yes
  fi

  say ""
  say "Tidy is installed."
  if [ "$made_app" = yes ]; then
    say "From now on, open the Tidy app: press Cmd+Space, type Tidy, press Return."
    say "It opens in your web browser. (It's in $apps; you can drag it to your Dock.)"
  fi
  if [ "$needs_new_window" = yes ]; then
    say "Prefer Terminal? Open a new window and type:  tidy"
  else
    say "Prefer Terminal? Type:  tidy"
  fi

  # 6. Offer to start now. The script itself arrives through a pipe, so questions
  # are read from the keyboard (/dev/tty) instead.
  if { : < /dev/tty; } 2>/dev/null; then
    local answer=""
    printf "\nOpen Tidy now? (y/n) " > /dev/tty
    read -r answer < /dev/tty || answer=""
    case "$answer" in
      y|Y|yes|YES|Yes)
        echo
        if [ "$made_app" = yes ]; then
          open "$apps/Tidy.app"
          say "Tidy is opening in your web browser. You can close this Terminal window."
        else
          "$command" web < /dev/tty || true
        fi
        ;;
    esac
  fi
}

say() { printf '%s\n' "$*"; }

# Makes Tidy.app: a tiny app that opens Tidy's page in your web browser.
#
# Why it goes through Terminal: macOS only asks "Allow access to Downloads?" for
# apps it can show a window for. A tiny app made by a script runs in the
# background, so macOS quietly says no and never asks. Terminal is a real app,
# so macOS asks properly. Terminal shows a small "Tidy is running" window.
#
# An existing Tidy.app is left alone, unless it's one this installer made
# (it has Tidy's own ID inside), which gets updated.
make_app() {
  local app="$1" tidy="$2" script="$3"
  local id="io.github.nicobrand06.tidy"

  if [ -e "$app" ] && ! grep -qs "$id" "$app/Contents/Info.plist"; then
    say "  $app already exists and isn't Tidy's, so I left it alone."
    return 1
  fi

  # What Terminal runs. It lives in Tidy's own folder, so it's always rewritten.
  cat > "$script" <<SCRIPT
#!/bin/bash
# Opened by the Tidy app. Made by the Tidy installer.
clear
printf '\n  Tidy is open in your web browser.\n'
printf '  Leave this window open while you tidy. When you are done, press "Close Tidy" on the page.\n\n'
printf '  If your Mac asks whether Terminal can access a folder, click Allow:\n'
printf '  that is how Tidy is allowed to sort it.\n\n'
"$tidy" web > /dev/null
printf '  Tidy has closed. You can close this window.\n'
SCRIPT
  chmod +x "$script"

  local verb="Added"
  [ -e "$app" ] && verb="Updated"
  mkdir -p "$app/Contents/MacOS"
  cat > "$app/Contents/Info.plist.new" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleName</key><string>Tidy</string>
  <key>CFBundleDisplayName</key><string>Tidy</string>
  <key>CFBundleIdentifier</key><string>$id</string>
  <key>CFBundleExecutable</key><string>Tidy</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleVersion</key><string>2</string>
  <key>LSUIElement</key><true/>
</dict>
</plist>
PLIST
  mv -f "$app/Contents/Info.plist.new" "$app/Contents/Info.plist"
  cat > "$app/Contents/MacOS/Tidy.new" <<LAUNCH
#!/bin/bash
# Opens Terminal, which starts Tidy and opens its page in your web browser.
exec open -a Terminal "$script"
LAUNCH
  chmod +x "$app/Contents/MacOS/Tidy.new"
  mv -f "$app/Contents/MacOS/Tidy.new" "$app/Contents/MacOS/Tidy"
  say "  $verb the Tidy app: $app"
}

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
