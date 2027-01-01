# MBSmesh offline flasher

The [MBSmesh flasher](https://github.com/saginawsnowman-eng/mbsmesh-flasher) in a folder. It flashes and
configures MeshCore boards over a USB cable **with no internet**. The page opens in your browser, but
everything it loads comes from this folder.

**Experimental. Use at your own risk.**

## Download

Get it from [the latest release](https://github.com/saginawsnowman-eng/mbsmesh-offline-flasher/releases/latest):

| Computer | File | Size |
|---|---|---|
| Linux, Mac | `MBSmesh-offline-flasher.tar.xz` | about 60 MB |
| Windows | `MBSmesh-offline-flasher.zip` | about 370 MB |

Unpacked it takes about 655 MB. Don't use GitHub's green "Code" button; that copy has no firmware.

## Get ready while you have internet

Everyone needs Chrome, Chromium, Edge or Brave **already installed**. Firefox and Safari can't talk to
USB boards. In Brave, open `brave://flags` and enable **Web Serial API**. iPhones and iPads won't work.

| | Linux | Mac | Windows |
|---|---|---|---|
| Unpack | Right-click, **Extract Here** | Double-click the download | Right-click, **Extract All** |
| Also needed | Python 3 (part of Linux Mint) | Python 3 from [python.org](https://www.python.org/downloads/) | Nothing |
| One time | `bash setup-usb.sh` in a terminal, if this computer has never flashed a board | | Plug in each kind of board you own and let Windows find its driver |

Then do one full run with Wi-Fi off: flash a spare board, set it up, and verify it.

## Start and update

| | Linux | Mac | Windows |
|---|---|---|---|
| **Start** | `start.sh` | `start-mac.command` | `start-windows.bat` |
| **Update** (needs internet) | `update.sh` | `update-mac.command` | `update-windows.bat` |

Double-click the file. On Linux choose **Run in Terminal**, or type `bash start.sh`. The page opens at
http://localhost:8096. Keep the start window open while you work, and close it to stop.

**The first time, your computer may warn you** because these files aren't signed by a company:

- **Mac:** open Terminal, type `bash ` with a space after it, drag `start-mac.command` onto the window and press Enter.
- **Windows:** on "Windows protected your PC", choose **More info**, then **Run anyway**.

**Update** gets the newest page, MBS settings and firmware together. Run it every month or so, and before
storm season. If the download fails, your old kit keeps working. Update also repairs damaged files.

## Carry it on a USB stick

Copy the whole folder to a stick. One folder works on all three systems. Copy it off the stick before use
if you can, because it starts faster. On Linux, sticks formatted for Windows need `bash start.sh`.
`python3 tools/check.py` confirms that no file is missing or damaged.

## What is different from the online flasher

| Online | Offline kit |
|---|---|
| Checks the repeater's ID against known repeaters | Not checked. The page shows the ID so you can check it later |
| Map, address search, "use my location" | Type latitude and longitude, or leave them empty |
| Location required for repeaters | Optional |
| Always the newest firmware and settings | Whatever the last update brought |

The settings sent to boards are the same. Thumb Mesh settings are at http://localhost:8096/thumb.
The board's clock is set from this computer's clock, so check the computer's time first.

## Backups

At the end of setup the page offers a backup file with the board's private key, password or PIN, and
settings. **Keep it private**: anyone who has it can copy the board's identity. It stays on this computer.

## If something goes wrong

- **The board isn't in the browser's list.** Try another cable (some only charge). On Linux, run
  `bash setup-usb.sh` and plug the board in again. On Windows or an older Mac, the board may need a
  CP210x or CH340 USB driver, which needs internet to get.
- **A CH340 board never shows up on Linux.** Braille display support (`brltty`) can take over that chip.
  If you don't use a braille display: `sudo apt remove brltty`.
- **A Mac says "Disk Not Ejected Properly"** after you copy a `.uf2` file. That's normal: the board restarted.
- **"Is the start window still open?"** Start the kit again and refresh the page.

Questions? Email flasher@mbsmesh.com.

## For maintainers

GitHub Actions (`.github/workflows/kit.yml`) runs on every push and every Monday. It downloads the newest
firmware, builds the kit, and tests the launchers, flashing and updating on Linux, Mac and Windows with a
pretend board. If all of that passes on `main` and something changed, it publishes a release.
The one exception: when GitHub has no free Mac to test on, it publishes without the Mac test. The Update
launchers download the latest release.

- **When the online flasher's settings change**, the "Settings match the online flasher" job fails and lists
  the differences. Make the same change in `site/index.html` here.
- **Quiet repositories.** GitHub switches off scheduled runs in a public repository after 60 days with no
  activity. Re-enable the workflow in the Actions tab.
- **The repository must stay public**, or the Update launchers can't download.
- `tools/server.py` and `tools/server.ps1` do the same job, as do `update.py` and `update.ps1`. Change both.
- **Your own copy:** fork this, change the address in `tools/update.py` and `tools/update.ps1`, the one in
  `tests/settings.py`, and the settings, wording and artwork in `site/`.

To build it yourself: `python3 build/refresh.py`, then `python3 build/package.py`. The result is in `dist/`.

## Licence

Code: [MIT](LICENSE). Firmware, bootloaders, pictures and libraries keep their authors' terms, see
`site/licenses.txt`. The MBS logo and artwork belong to MBS Mesh.
