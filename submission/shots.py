"""Take the app pictures used in the README and the deck, from a fresh copy of the example project."""
import shutil, socket, subprocess, sys, tempfile, time
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent; ROOT = HERE.parent; t = Path(tempfile.mkdtemp()); shutil.copytree(sys.argv[1] if len(sys.argv) > 1 else ROOT / "src/helmetgauge/demo", t / "p")
with socket.socket() as s: s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
srv = subprocess.Popen([shutil.which("helmetgauge") or str(Path.home() / ".venvs/helmetgauge/bin/helmetgauge"), "open", str(t / "p"), "--port", str(port), "--no-browser"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    with sync_playwright() as pw:
        for _ in range(60):
            with socket.socket() as s:
                if not s.connect_ex(("127.0.0.1", port)): break
            time.sleep(.25)
        b = pw.chromium.launch(channel="chrome", headless=True); p = b.new_page(viewport=dict(width=1440, height=810), device_scale_factor=2)
        for n in ("find", "check", "act", "prove", "india"):
            p.goto(f"http://127.0.0.1:{port}/?{n}#{'find' if n == 'india' else n}"); p.wait_for_timeout(5000)  # the map needs a moment
            if n == "india": p.click("[data-level=india]"); p.wait_for_timeout(6000)
            p.screenshot(path=str(HERE / f"src/shots/{n}.png"))
        b.close()
finally: srv.terminate(); shutil.rmtree(t)
for n in ("find", "check", "act", "prove", "india"): shutil.copy(HERE / f"src/shots/{n}.png", ROOT / f"docs/pictures/{n}.png")
