#!/usr/bin/env python3
"""The kit must send boards the same settings as the online flasher. Fails when the two differ.
Usage: settings.py [online index.html]. Without a file it reads the online flasher's repository."""
import json, os, re, sys, urllib.request
LIVE = "https://raw.githubusercontent.com/saginawsnowman-eng/mbsmesh-flasher/main/site/index.html"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def settings(page):
    found = json.loads(re.search(r"const SETTINGS=(\[.*?\]);", page, re.S).group(1))
    found += sorted(set(re.findall(r'cmd\("([^"]+)"', page)) - {"set prv.key "})  # the kit never changes the key
    found += re.findall(r'<option value="([\d.]+,[\d.]+)">', page)
    found += re.search(r"const BACKUP=\((.*?)\)\.split", page, re.S).group(1).split() + re.findall(r'const BACKUP_COMPANION=[^\n]*', page)
    return found + re.findall(r'const (?:GROUP|SCOPE|DOMAIN)=[^\n]*', page)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as f: live = f.read()
    else: live = urllib.request.urlopen(LIVE, timeout=60).read().decode()
    with open(os.path.join(ROOT, "site/index.html"), encoding="utf-8") as f: page = f.read()
    ours, theirs = settings(page), settings(live)
    delays = [float(x) for v in re.findall(r'<option value="([\d.]+,[\d.]+)">', page) for x in v.split(",")]
    if not delays or max(delays) > 2: sys.exit("The firmware only accepts transmit delays from 0 to 2.")
    reader = page[page.index("async function readBackup("):page.index("async function offerBackup(")]
    if reader.count("log(") != 1 or "cmd(" in reader: sys.exit("The backup must not put secrets in Messages.")
    if ours == theirs: sys.exit(print(f"All {len(ours)} settings match the online flasher."))
    print("The online flasher has changed. Copy these into site/index.html:")
    for x in theirs:
        if x not in ours: print("  online only:", x)
    for x in ours:
        if x not in theirs: print("  kit only:   ", x)
    sys.exit(1)
