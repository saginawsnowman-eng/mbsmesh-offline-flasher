#!/usr/bin/env python3
"""Update the whole kit: page, MBS settings, firmware and launchers. Needs internet while it runs.

Everything is downloaded and checked first, so a dropped connection leaves the old kit working.
Files you added to the folder yourself are left alone.
"""
import lzma, os, shutil, ssl, subprocess, sys, tarfile, urllib.error, urllib.request
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check import ROOT, SUMS, digest

BASE = os.environ.get("MBSMESH_UPDATE_URL", "https://github.com/saginawsnowman-eng/mbsmesh-offline-flasher/releases/latest/download/")
NEW = os.path.join(ROOT, ".update")

def download(name, path):
    print(f"  Downloading {name}...", flush=True)
    try:
        with urllib.request.urlopen(BASE + name, timeout=60) as r, open(path, "wb") as f: shutil.copyfileobj(r, f, 1 << 20)
    except urllib.error.URLError as e:
        # Python from python.org on a Mac may not trust any website until it's set up. The Mac's own curl does.
        if not isinstance(e.reason, ssl.SSLCertVerificationError) or not shutil.which("curl"): raise
        if subprocess.run(["curl", "-fsSL", "-o", path, BASE + name]).returncode: raise

def listing(path):
    """{file: checksum} from a SHA256SUMS file. Paths that would leave the folder are refused."""
    with open(path, encoding="utf-8") as f: found = dict(reversed(line.rstrip("\n").split("  ", 1)) for line in f if line.strip())
    for p in found:
        if p.startswith("/") or "\\" in p or ":" in p or ".." in p.split("/"): raise ValueError("bad file name " + p)
    return found

def target(folder, path): return os.path.join(folder, *path.split("/"))

def main():
    if shutil.disk_usage(ROOT).free < 2 << 30: raise SystemExit("  Updating needs 2 GB of free space. Nothing was changed.")
    shutil.rmtree(NEW, ignore_errors=True); os.mkdir(NEW)
    try:
        sums = os.path.join(NEW, "SHA256SUMS")
        download("SHA256SUMS", sums)
        want = listing(sums)
        have = listing(SUMS) if os.path.isfile(SUMS) else {}
        # Compare with the files themselves, so an update also repairs a damaged kit.
        changed = [p for p in want if not os.path.isfile(target(ROOT, p)) or digest(target(ROOT, p)) != want[p]]
        if not changed and have == want: return print("  Already up to date.")
        archive = os.path.join(NEW, "kit.tar.xz")
        if changed:
            download("MBSmesh-offline-flasher.tar.xz", archive)
            print("  Unpacking and checking...", flush=True)
            waiting = set(changed)
            with tarfile.open(archive, "r|xz") as tar:
                for member in tar:
                    path = member.name.partition("/")[2]
                    if path not in waiting or not member.isfile(): continue
                    out = target(NEW, path); os.makedirs(os.path.dirname(out), exist_ok=True)
                    with open(out, "wb") as f: shutil.copyfileobj(tar.extractfile(member), f, 1 << 20)
                    if digest(out) != want[path]: raise ValueError("damaged download: " + path)
                    os.chmod(out, 0o755 if member.mode & 0o100 else 0o644)
                    waiting.remove(path)
            if waiting: raise ValueError("the download is missing " + min(waiting))
        # Firmware first and the list that points to it last, so the kit works even if this is interrupted.
        for path in sorted(changed, key=lambda p: (not p.startswith("site/fw/"), p == "site/manifest.json")):
            os.makedirs(os.path.dirname(target(ROOT, path)), exist_ok=True)
            os.replace(target(NEW, path), target(ROOT, path))
        os.replace(sums, SUMS)
        for path in have.keys() - want.keys():
            if os.path.isfile(target(ROOT, path)): os.remove(target(ROOT, path))
        print(f"  Updated. {len(changed)} files changed. Close the flasher if it was open, then start it again.")
    except (OSError, EOFError, ValueError, tarfile.TarError, lzma.LZMAError) as e:
        raise SystemExit(f"  Couldn't update: {e}\n  Check your internet connection and run this again.")
    finally: shutil.rmtree(NEW, ignore_errors=True)

if __name__ == "__main__": main()
