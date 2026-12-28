#!/bin/bash
# One-time USB setup for a Linux computer. Works without internet. Undo with:  bash setup-usb.sh remove
# It lets the person at the keyboard use the boards' USB ports, and stops ModemManager from
# talking to a board while you are flashing it.
RULES=/etc/udev/rules.d/70-mbsmesh.rules
if [ "$1" = remove ]; then
  sudo rm -f "$RULES" && sudo udevadm control --reload && echo "USB setup removed."
  exit
fi
echo "This adds one file, $RULES, and asks for your password."
sudo tee "$RULES" >/dev/null <<'RULE' || exit 1
# MBSmesh offline flasher: USB serial ports of MeshCore boards
# Espressif, CP210x, CH340, FTDI, Adafruit/RAK/Heltec nRF52, Seeed, Raspberry Pi, Nordic
SUBSYSTEM=="tty", ATTRS{idVendor}=="303a|10c4|1a86|0403|239a|2886|2e8a|1915", TAG+="uaccess", ENV{ID_MM_PORT_IGNORE}="1"
RULE
sudo udevadm control --reload && sudo udevadm trigger --subsystem-match=tty
echo "Done. Unplug your board, plug it back in, then run:  bash start.sh"
if dpkg -s brltty 2>/dev/null | grep -q '^Status: install ok installed'; then
  echo
  echo "Note: brltty (braille display support) is installed. On some versions it takes over boards with a"
  echo "CH340 USB chip. If such a board never shows up and you don't use a braille display:  sudo apt remove brltty"
fi
