#!/bin/bash
# Update the kit on Linux while you have internet. Double-click and choose "Run in Terminal", or type:  bash update.sh
cd "$(dirname "$0")" || exit 1
if [ "$(uname)" = Darwin ]; then exec bash update-mac.command; fi
python3 tools/update.py; read -rp "  Press Enter to close. "; exit
