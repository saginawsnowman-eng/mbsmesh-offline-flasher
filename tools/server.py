#!/usr/bin/env python3
"""Serve the flasher page to this computer only. Uses nothing but Python itself and never goes online."""
import functools, http.server, os, shutil, subprocess, sys, urllib.request

SITE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site")
PORTS = range(8096, 8106)
# The browser itself enforces this: the page may load from this folder and nowhere else.
POLICY = ("default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
          "img-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
MARK = "MBSmesh-offline"

class Handler(http.server.SimpleHTTPRequestHandler):
    server_version, sys_version = MARK, ""
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".js": "text/javascript", ".uf2": "application/octet-stream", ".bin": "application/octet-stream"}

    def send_head(self):
        # Refuse other names for this address, so no website can reach the kit through the browser.
        if self.headers.get("Host", "").rsplit(":", 1)[0] not in ("localhost", "127.0.0.1"):
            return self.send_error(403)
        if self.path.split("?")[0].rstrip("/") == "/thumb": self.path = "/index.html"
        return super().send_head()

    def end_headers(self):
        self.send_header("Content-Security-Policy", POLICY)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def list_directory(self, path): return self.send_error(404)
    def log_message(self, *args): pass

BROWSERS = ["chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "brave-browser",
            "microsoft-edge", "microsoft-edge-stable", "ungoogled-chromium", "vivaldi", "vivaldi-stable"]
FLATPAKS = ["org.chromium.Chromium", "io.github.ungoogled_software.ungoogled_chromium", "com.google.Chrome",
            "com.brave.Browser", "com.microsoft.Edge"]

MAC_APPS = ["Google Chrome", "Chromium", "Microsoft Edge", "Brave Browser", "Vivaldi"]

def browser():
    """The first installed browser that can talk to USB boards, as a command."""
    if os.environ.get("BROWSER"): return [os.environ["BROWSER"]]
    if sys.platform == "darwin":
        for app in MAC_APPS:
            if any(os.path.isdir(f"{folder}/{app}.app") for folder in ("/Applications", os.path.expanduser("~/Applications"))):
                return ["open", "-a", app]
        return None
    for name in BROWSERS:
        if shutil.which(name): return [name]
    if shutil.which("flatpak"):
        try: apps = subprocess.run(["flatpak", "list", "--app", "--columns=application"], capture_output=True, text=True, timeout=15).stdout.split()
        except (OSError, subprocess.TimeoutExpired): apps = []
        for app in FLATPAKS:
            if app in apps: return ["flatpak", "run", app]

def show(url):
    print(f"\n  The flasher is at  {url}\n", flush=True)
    if "--no-browser" in sys.argv: return
    command = browser()
    if command:
        print(f"  Opening it in {command[-1]}.", flush=True)
        subprocess.Popen(command + [url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    else:
        print("  No Chromium, Chrome, Edge or Brave found on this computer. Firefox can't talk to USB boards.\n"
              "  Install one of them while you have internet, then open the address above in it.", flush=True)

def already_running(port):
    try:
        direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        return direct.open(f"http://127.0.0.1:{port}/", timeout=2).headers.get("Server", "").startswith(MARK)
    except OSError: return False

def main():
    for port in PORTS:
        try: server = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Handler, directory=SITE))
        except OSError:
            if already_running(port): return show(f"http://localhost:{port}/")
            continue
        show(f"http://localhost:{port}/")
        print("  Keep this window open while you work. Press Ctrl+C or close it to stop.", flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: print("\n  Stopped.")
        return
    sys.exit("Ports 8096 to 8105 are all in use. Close other programs and try again.")

if __name__ == "__main__": main()
