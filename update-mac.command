#!/bin/bash
# Update the kit on a Mac while you have internet. Double-click it, or type:  bash update-mac.command
bash "$(dirname "$0")/tools/mac.sh" tools/update.py; read -rp "  Press Enter to close. "; exit
