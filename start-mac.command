#!/bin/bash
# Start the offline flasher on a Mac. Double-click it, or in Terminal type:  bash start-mac.command
bash "$(dirname "$0")/tools/mac.sh" tools/server.py "$@" || read -rp "  Press Enter to close. "
