#!/bin/bash
# Start the offline flasher. Double-click and choose "Run in Terminal", or type:  bash start.sh
cd "$(dirname "$0")" || exit 1
if [ "$(uname)" = Darwin ]; then exec bash start-mac.command "$@"; fi
if ! command -v python3 >/dev/null; then
  echo "Python 3 is missing. It comes with Linux Mint; reinstall it while you have internet."
  read -rp "Press Enter to close. "; exit 1
fi
if [ ! -e /etc/udev/rules.d/70-mbsmesh.rules ] && ! id -nG | grep -qw dialout; then
  echo "  USB is not set up on this computer yet, so boards may refuse to connect."
  echo "  Run this once:  bash setup-usb.sh"
fi
python3 tools/server.py "$@" || read -rp "Press Enter to close. "
