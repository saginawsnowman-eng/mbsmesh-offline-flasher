#!/usr/bin/env python3
"""Download the newest Keymind Cascade builds, OTAFIX bootloaders and board pictures into site/.

Part of building the kit. People using the kit run the Update launcher instead, which gets the finished kit.
"""
import hashlib, json, os, re, time, urllib.error, urllib.request, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.join(ROOT, "site"))
SENSE = ("https://github.com/oltaco/Adafruit_nRF52_Bootloader_OTAFIX/releases/download/0.9.2-OTAFIX2.1-BP1.2/"
         "update-xiao_nrf52840_ble_sense_bootloader-0.9.2-OTAFIX2.1-BP1.2_nosd.uf2")

def get(url):
    headers = {"User-Agent": "mbsmesh-offline"}
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    attempts = 4
    for attempt in range(attempts):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120).read()
        except OSError as e:
            if isinstance(e, urllib.error.HTTPError) and e.code == 404: raise
            print(f"retry {attempt + 1}/{attempts} {url.split('?')[0]}: {e}", flush=True)
            if attempt == attempts - 1: raise
            time.sleep(5 * (attempt + 1))

def save(path, data):
    with open(path + ".tmp", "wb") as f:
        f.write(data)
    os.replace(path + ".tmp", path)

def fetch(folder, name, ext, url, digest):
    """Download one file under a short name (encrypted home folders reject long ones)."""
    path = folder + "/" + name[:60] + "-" + hashlib.sha1(name.encode()).hexdigest()[:10] + ext
    if not os.path.exists(path):
        data = get(url)
        if digest and digest.split(":")[-1] != hashlib.sha256(data).hexdigest():
            raise SystemExit("Checksum mismatch: " + name)
        save(path, data)
    return path

def hardware(name):
    """Board a build is for, e.g. RAK_4631_repeater-v1... -> RAK_4631."""
    hw = re.split(r"_(?:repeater|companion)", name, flags=re.I)[0]
    return re.sub(r"_(?:unified|femon|femoff|lora_ota)$", "", hw)

def usb_package(assets, uf2_name, uf2_path, manifest):
    """The same build as a serial DFU package, so nRF52 boards can be flashed from the page."""
    zips = [a for a in assets if a["name"] == uf2_name[:-4] + ".zip"]
    if not zips: return
    path = fetch("fw", zips[0]["name"], ".zip", zips[0]["browser_download_url"], zips[0].get("digest"))
    try:
        with zipfile.ZipFile(path) as z:
            app = json.loads(z.read("manifest.json"))["manifest"]["application"]
            if {app["bin_file"], app["dat_file"]} <= set(z.namelist()):
                manifest["dfu"][uf2_path] = path
    except (zipfile.BadZipFile, KeyError, ValueError) as e:
        print(f"not a USB package: {zips[0]['name']}: {e}")

def builds(assets, manifest):
    boards = {}
    for a in assets:
        name = a["name"]
        if not (name.endswith("-merged.bin") or name.endswith(".uf2")): continue
        if "with-bootloader" in name.lower(): continue  # these also replace the bootloader
        ext = "-merged.bin" if name.endswith("-merged.bin") else ".uf2"
        # One card per build variant, so different builds never overwrite each other.
        board = re.sub(r"-v\d+\.\d+.*$|-merged\.bin$|\.uf2$", "", name)
        board = re.sub(r"_repeater|_unified|_lora_ota", "", board, flags=re.I)
        if "reduced-ota" in name: board += " reduced sensors"
        boards[board] = fetch("fw", name, ext, a["browser_download_url"], a.get("digest"))
        manifest["originals"][board] = name
        if ext == ".uf2": usb_package(assets, name, boards[board], manifest)
        manifest["hardware"][board] = hardware(name)
    return boards

def firmware():
    """Keymind Cascade builds. One version is spread over several releases."""
    rels = json.loads(get("https://api.github.com/repos/mikecarper/MeshCore/releases?per_page=100"))
    main = next((r for r in rels if r["tag_name"].startswith("lora-ota-v") and "keymind-cascade" in r["tag_name"]
                 and not r["prerelease"]), None)
    if not main: raise SystemExit("No Keymind Cascade release found; keeping the old list")
    version = main["tag_name"][len("lora-ota-"):]
    wanted = {p + version for p in ("lora-ota-", "lora-ota-2-", "lora-ota-3-", "full-profiles-")}
    repeaters = [a for r in rels if r["tag_name"] in wanted for a in r["assets"] if "_repeater" in a["name"].lower()]
    companions = [a for r in rels if r["tag_name"] == version for a in r["assets"] if "_companion_radio" in a["name"]]
    os.makedirs("fw", exist_ok=True)
    manifest = {"version": version.split("-halo")[0], "originals": {}, "hardware": {}, "dfu": {}}
    manifest["boards"] = builds(repeaters, manifest)
    manifest["companions"] = builds(companions, manifest)
    if not manifest["boards"]: raise SystemExit("No firmware found; keeping the old files")
    return manifest

def bootloaders(manifest):
    """OTAFIX bootloader updates for nRF52 boards, matched by the publisher's own board list."""
    rels = json.loads(get("https://api.github.com/repos/mikecarper/Adafruit_nRF52_Bootloader_OTAFIX/releases?per_page=10"))
    rel = next(r for r in rels if not r["prerelease"])
    listing = next(a for a in rel["assets"] if a["name"] == "bootloader-manifest.json")
    os.makedirs("boot", exist_ok=True)
    manifest["boot"] = {}
    for p in json.loads(get(listing["browser_download_url"]))["profiles"]:
        u = p["files"].get("uf2")
        if not u or not (u["name"].startswith("update-") and u["name"].endswith(".uf2")): continue
        path = fetch("boot", u["name"], ".uf2", u["url"], u["sha256"])
        for hw in p.get("meshcoreHardware", []):
            manifest["boot"][hw] = {"file": path, "name": u["name"], "label": p["label"], "version": rel["tag_name"]}
    # The XIAO Sense needs a different file from the plain XIAO.
    manifest["sense"] = {"file": fetch("boot", SENSE.rsplit("/", 1)[1], ".uf2", SENSE, None), "name": SENSE.rsplit("/", 1)[1]}

FLASHER = "https://raw.githubusercontent.com/meshcore-dev/flasher.meshcore.io/main/"

def pictures(manifest):
    """Board names and drawings from the official flasher (MIT licensed)."""
    devices = json.loads(get(FLASHER + "config.json"))["device"]
    os.makedirs("img", exist_ok=True)
    info = {}
    for d in devices:
        img = re.search(r"/img/([\w.-]+)", d.get("tooltip", ""))
        patterns = [p for fw in d.get("firmware", []) if fw.get("role") == "repeater"
                    for p in fw.get("github", {}).get("files", {}).values()]
        for board, path in manifest["boards"].items():
            name = manifest["originals"][board]
            if not any(re.match(p, name) for p in patterns): continue
            entry = {"name": d["name"]}
            if img:
                local = "img/" + img.group(1)
                if not os.path.exists(local): save(local, get(FLASHER + local))
                entry["img"] = local
            info[board] = entry
    by_hardware = {manifest["hardware"][b]: v for b, v in info.items()}
    for board in manifest["companions"]:
        if manifest["hardware"][board] in by_hardware: info[board] = by_hardware[manifest["hardware"][board]]
    manifest["info"] = info

def prune(manifest):
    """Remove downloads the new list no longer uses."""
    used = set(manifest["boards"].values()) | set(manifest["companions"].values()) | set(manifest["dfu"].values())
    used |= {b["file"] for b in manifest["boot"].values()} | {manifest["sense"]["file"]}
    used |= {i["img"] for i in manifest["info"].values() if "img" in i}
    for folder in ("fw", "boot", "img"):
        for name in os.listdir(folder):
            if f"{folder}/{name}" not in used: os.remove(f"{folder}/{name}")

def main():
    print("Getting the firmware list...", flush=True)
    try:
        manifest = firmware()
        pictures(manifest)
        bootloaders(manifest)
    except OSError as e:
        raise SystemExit(f"Couldn't download everything ({e}).")
    manifest["collected"] = time.strftime("%Y-%m-%d")
    save("manifest.json", json.dumps(manifest).encode())
    prune(manifest)
    print(f"Done: {manifest['version']}, {len(manifest['boards'])} repeater and {len(manifest['companions'])} companion builds.")

if __name__ == "__main__": main()
