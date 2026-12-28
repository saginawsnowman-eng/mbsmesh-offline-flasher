#!/usr/bin/env python3
"""Check that every file in the kit is present and undamaged. Needs no internet."""
import hashlib, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUMS = os.path.join(ROOT, "SHA256SUMS")

def digest(path):
    found = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20): found.update(block)
    return found.hexdigest()

def problems():
    bad = []
    with open(SUMS) as f: listed = [line.rstrip("\n").split("  ", 1) for line in f]
    for want, path in listed:
        full = os.path.join(ROOT, path)
        if not os.path.isfile(full): bad.append("missing: " + path)
        elif digest(full) != want: bad.append("changed or damaged: " + path)
    return len(listed), bad

if __name__ == "__main__":
    count, bad = problems()
    print("\n".join(bad) if bad else f"All {count} files are present and undamaged.")
    sys.exit(bool(bad))
