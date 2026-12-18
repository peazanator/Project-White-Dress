#!/bin/bash
# Double-click this file to run the Screenshot Tool on a Mac.
# The first time, it sets itself up (a few minutes). After that it starts right away.

cd "$(dirname "$0")" || exit 1
clear
echo "=============================================="
echo "               Screenshot Tool"
echo "=============================================="
echo

say_dialog() {
  osascript -e "display dialog \"$1\" buttons {\"OK\"} default button \"OK\" with title \"Screenshot Tool\"" >/dev/null 2>&1
}

# 1. Find Python 3.9 or newer (without triggering Apple's developer-tools pop-up).
PY=""
for cand in /Library/Frameworks/Python.framework/Versions/3.*/bin/python3 \
            /opt/homebrew/bin/python3 /usr/local/bin/python3; do
  if [ -x "$cand" ] && "$cand" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' 2>/dev/null; then
    PY="$cand"
  fi
done
if [ -z "$PY" ] && xcode-select -p >/dev/null 2>&1 && [ -x /usr/bin/python3 ]; then
  PY=/usr/bin/python3
fi

if [ -z "$PY" ]; then
  echo "Python isn't installed yet. Opening the download page for you..."
  say_dialog "Python needs to be installed first (one time only).\n\n1. On the page that opens, click the yellow 'Download Python' button.\n2. Open the downloaded file and click Continue / Agree / Install until it finishes.\n3. Then double-click 'Start Screenshot Tool (Mac)' again."
  open "https://www.python.org/downloads/macos/"
  exit 0
fi
echo "Using Python: $PY"

# 2. One-time setup: a private copy of Python's add-ons, kept in the .venv folder.
STAMP=".venv/.installed-$(shasum requirements.txt | cut -c1-12)"
if [ ! -f "$STAMP" ]; then
  echo
  echo "First-time setup: installing what the tool needs. This takes a few minutes..."
  rm -rf .venv
  "$PY" -m venv .venv || { say_dialog "Setup failed while creating the Python environment. See the Terminal window for details."; exit 1; }
  .venv/bin/python -m pip install --quiet --upgrade pip
  .venv/bin/python -m pip install --quiet -r requirements.txt || { say_dialog "Setup failed while installing add-ons. Check your internet connection and try again."; exit 1; }
  touch "$STAMP"
  echo "Setup complete."
fi

# 3. Run the tool with pop-up windows.
echo
.venv/bin/python shoot.py --gui
echo
echo "You can close this window."
