#!/usr/bin/env python3
"""Test an unpacked kit through this system's own launchers.
Usage: kit.py <unpacked kit> <dist folder>. Changes the unpacked kit, so give it a copy.
START and UPDATE can name other launcher commands to test."""
import functools, http.client, http.server, os, shlex, signal, subprocess, sys, threading, time
KIT, DIST = map(os.path.abspath, sys.argv[1:3])
HERE = os.path.dirname(os.path.abspath(__file__))
WINDOWS, MAC = os.name == "nt", sys.platform == "darwin"
START = shlex.split(os.environ.get("START", "")) or (["cmd", "/c", "start-windows.bat", "-NoBrowser"] if WINDOWS else
        ["bash", "start-mac.command" if MAC else "start.sh", "--no-browser"])
UPDATE = shlex.split(os.environ.get("UPDATE", "")) or (["cmd", "/c", "update-windows.bat"] if WINDOWS else
         ["bash", "update-mac.command" if MAC else "update.sh"])
bad = []

def ok(good, what):
    print("PASS" if good else "FAIL", what, flush=True)
    if not good: bad.append(what)

def ask(path, host="localhost:8096"):
    c = http.client.HTTPConnection("localhost", 8096, timeout=5)
    c.request("GET", path, headers={"Host": host}); r = c.getresponse(); r.body = r.read(); return r

def start():
    extra = {} if WINDOWS else {"start_new_session": True}
    p = subprocess.Popen(START, cwd=KIT, stdin=subprocess.DEVNULL, **extra)
    for _ in range(100):
        try: ask("/"); return p
        except OSError: time.sleep(.3)
    sys.exit("FAIL the launcher didn't start the page")

def stop(p):
    if WINDOWS: subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
    else: os.killpg(p.pid, signal.SIGTERM)
    p.wait()

def check(): return subprocess.run([sys.executable, "tools/check.py"], cwd=KIT, capture_output=True, text=True)

def page():
    p = start()
    try:
        r = ask("/")
        ok(r.status == 200 and b"offline flasher" in r.body and "connect-src 'self'" in r.getheader("Content-Security-Policy", ""), "page served with its lock-down policy")
        ok(ask("/", "evil.example:8096").status in (400, 403, 404), "other host names refused")
        ok(ask("/fw/").status == 404, "no folder listing")
        for path in ("/../README.md", "/..%2fREADME.md", "/..%5cREADME.md"): ok(b"MBSmesh" not in ask(path).body, "can't read outside the site folder: " + path)
        ok(ask("/thumb").body == r.body, "/thumb works")
        again = subprocess.run(START, cwd=KIT, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
        ok("localhost:8096" in again.stdout, "starting twice reuses the running page")
        ok(subprocess.run(["node", os.path.join(HERE, "browser.js"), KIT, *os.environ.get("JOBS", "").split()], env={**os.environ, "PYTHON": sys.executable}).returncode == 0, "browser tests")
    finally: stop(p)

def update():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    def serve(folder):
        s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=folder))
        threading.Thread(target=s.serve_forever, daemon=True).start(); return f"http://127.0.0.1:{s.server_port}/"
    def run(url):
        r = subprocess.run(UPDATE, cwd=KIT, stdin=subprocess.DEVNULL, capture_output=True, text=True, env={**os.environ, "MBSMESH_UPDATE_URL": url}, timeout=600)
        print(r.stdout.strip(), r.stderr.strip(), flush=True); return r.stdout + r.stderr
    good = serve(DIST)
    full = lambda p: os.path.join(KIT, *p.split("/"))
    ok("Already up to date" in run(good), "a current kit is left alone")
    # Make it an old, damaged kit: a changed page, missing firmware, a file later dropped, and something of the user's own.
    firmware = "site/fw/" + sorted(os.listdir(full("site/fw")))[5]
    os.remove(full(firmware))
    with open(full("site/index.html"), "a") as f: f.write("old")
    for p in ("site/fw/dropped.uf2", "my-notes.txt"):
        with open(full(p), "w") as f: f.write("x")
    with open(full("SHA256SUMS"), "a", newline="\n") as f: f.write("0" * 64 + "  site/fw/dropped.uf2\n")
    before = open(full("SHA256SUMS")).read()
    ok("Couldn't update" in run("http://127.0.0.1:9/"), "no internet is reported")
    ok(open(full("SHA256SUMS")).read() == before and os.path.exists(full("site/fw/dropped.uf2")), "a failed update changes nothing")
    run(good)
    r = check(); ok(r.returncode == 0, "updated kit is complete: " + r.stdout.strip()[:200])
    ok(not os.path.exists(full("site/fw/dropped.uf2")), "dropped firmware removed")
    ok(os.path.exists(full("my-notes.txt")), "the user's own file kept")
    ok(not os.path.exists(full(".update")), "nothing left behind")
    if not WINDOWS: ok(os.access(full("start.sh"), os.X_OK), "launchers still run by double-click")

r = check(); ok(r.returncode == 0, "kit is complete: " + r.stdout.strip()[:200])
if "--update-only" not in sys.argv: page()
if "--page-only" not in sys.argv: update()
sys.exit("FAILED: " + "; ".join(bad) if bad else 0)
