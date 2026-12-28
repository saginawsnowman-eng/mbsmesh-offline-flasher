#!/bin/bash
# Shared by the two Mac launchers: find Python, then run the given tool with it.
cd "$(dirname "$0")/.." || exit 1
# macOS has a stand-in "python3" that only offers a download, so look for a real one.
PYTHON=
for p in /Library/Frameworks/Python.framework/Versions/Current/bin/python3 /opt/homebrew/bin/python3 /usr/local/bin/python3; do
  if [ -x "$p" ]; then PYTHON=$p; break; fi
done
if [ -z "$PYTHON" ] && xcode-select -p >/dev/null 2>&1 && /usr/bin/python3 -c "" 2>/dev/null; then PYTHON=/usr/bin/python3; fi
if [ -z "$PYTHON" ]; then
  echo
  echo "  Python 3 is not installed on this Mac. While you have internet, get it from"
  echo "  python.org/downloads, then start this again. It's a one-time install."
  exit 1
fi
exec "$PYTHON" "$@"
