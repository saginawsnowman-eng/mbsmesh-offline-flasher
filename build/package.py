#!/usr/bin/env python3
"""Make the downloads in dist/: the kit as .tar.xz and .zip, plus SHA256SUMS. Run refresh.py first."""
import hashlib, lzma, os, shutil, sys, tarfile, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST, NAME = os.path.join(ROOT, "dist"), "MBSmesh-offline-flasher"
TOP = ["LICENSE", "README.md", "start.sh", "update.sh", "setup-usb.sh", "start-mac.command", "update-mac.command",
       "start-windows.bat", "update-windows.bat", "site", "tools"]

def files():
    for top in TOP:
        path = os.path.join(ROOT, top)
        if os.path.isfile(path): yield top
        for folder, dirs, names in os.walk(path):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            for name in sorted(names): yield os.path.relpath(os.path.join(folder, name), ROOT).replace(os.sep, "/")

def main():
    os.makedirs(DIST, exist_ok=True)
    kit = list(files())
    if "site/manifest.json" not in kit: sys.exit("No firmware yet. Run build/refresh.py first.")
    sums = os.path.join(DIST, "SHA256SUMS")
    with open(sums, "w", newline="\n") as out:
        for p in kit:
            with open(os.path.join(ROOT, p), "rb") as f: out.write(f"{hashlib.sha256(f.read()).hexdigest()}  {p}\n")
    entries = [(os.path.join(ROOT, p), p) for p in kit] + [(sums, "SHA256SUMS")]
    # Builds for different boards are very alike, so a large window shrinks the archive about tenfold.
    squeeze = [{"id": lzma.FILTER_LZMA2, "preset": 1, "dict_size": 256 << 20}]
    with lzma.open(os.path.join(DIST, NAME + ".tar.xz"), "wb", filters=squeeze) as xz, tarfile.open(fileobj=xz, mode="w|") as tar:
        for full, p in entries:
            info = tar.gettarinfo(full, f"{NAME}/{p}")
            info.uid = info.gid = 0; info.uname = info.gname = ""
            info.mode = 0o755 if p.endswith((".sh", ".command")) else 0o644
            with open(full, "rb") as f: tar.addfile(info, f)
    with zipfile.ZipFile(os.path.join(DIST, NAME + ".zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for full, p in entries: z.write(full, f"{NAME}/{p}")
    for n in sorted(os.listdir(DIST)): print(f"{os.path.getsize(os.path.join(DIST, n)) >> 20:5} MB  {n}")

if __name__ == "__main__": main()
