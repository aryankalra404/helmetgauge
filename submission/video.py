"""Record the demo video. The app on screen is the real app, driven live on a copy of the example project.
Usage: python submission/video.py [--draft]     needs macOS (voice), Google Chrome, and: pip install playwright av pillow
Street pictures and marked pictures are read from submission/src/shots/. Words are in submission/src/script.json."""
import io, json, shutil, socket, subprocess, sys, tempfile, time
from pathlib import Path
import av, numpy as np
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent; SHOTS = HERE / "src/shots"; DRAFT, PEEK = "--draft" in sys.argv or "--peek" in sys.argv, "--peek" in sys.argv
FPS, W, H, BAR, RATE = (2 if PEEK else 10 if DRAFT else 30), 1920, 1080, 120, 44100
S = json.load(open(HERE / "src/script.json")); TRUTH = json.load(open(HERE.parent / "local/demo_truth.json"))
font = lambda s, w="Bold": (lambda f: (f.set_variation_by_axes([{"Bold": 750, "Text": 450}[w]]), f)[1])(ImageFont.truetype(str(HERE / "src/overpass.ttf"), s))
tmp = Path(tempfile.mkdtemp(prefix="hgvideo-"))

# ---- voice: one clip per line, so that pictures can follow the words
def speak(k, text):
    f = tmp / f"{k}.aiff"; subprocess.run(["say", "-v", S["voice"], "-r", str(S["speed"]), "-o", str(f), text], check=True)
    r, out = av.AudioResampler("flt", "mono", RATE), []
    with av.open(str(f)) as c:
        for a in c.decode(audio=0): out += [x.to_ndarray()[0] for x in r.resample(a)]
    return np.concatenate(out + [x.to_ndarray()[0] for x in r.resample(None)])
for k, l in enumerate(S["lines"]): l["sound"] = speak(k, l.get("say", l["text"])); l["len"] = max(len(l["sound"]) / RATE + l.get("rest", .35), l.get("min", 0))
total = sum(l["len"] for l in S["lines"]); print("length %.1f s" % total)
if total > 119: sys.exit("Too long: the limit is 2 minutes.")

# ---- picture out
name = tmp / "v.mp4"; box = av.open(str(name), "w", options={"movflags": "+faststart"}); vs = box.add_stream("libx264", rate=FPS); vs.width, vs.height, vs.pix_fmt = W, H, "yuv420p"; vs.options = {"crf": "20", "preset": "medium"}
sound = box.add_stream("aac", rate=RATE); sound.codec_context.bit_rate = 128000; sound.codec_context.layout = "mono"
F = {"big": font(118), "mid": font(50), "cap": font(35, "Text"), "small": font(25, "Text")}; caps = {}
def bar(text):
    if text not in caps:
        b = Image.new("RGB", (W, BAR), "#14202b"); d = ImageDraw.Draw(b); words, rows = text.split(), [""]
        for w in words:
            if d.textlength(rows[-1] + " " + w, F["cap"]) > W - 240: rows.append("")
            rows[-1] = (rows[-1] + " " + w).strip()
        for j, r in enumerate(rows): d.text((W / 2, BAR / 2 + (j - (len(rows) - 1) / 2) * 44), r, "white", F["cap"], anchor="mm")
        caps[text] = b
    return caps[text]
count = 0
def put(im, text):
    global count
    page = Image.new("RGB", (W, H)); page.paste(im, (0, 0)); page.paste(bar(text), (0, H - BAR)); fr = av.VideoFrame.from_image(page); fr.pts = count; count += 1
    for p in vs.encode(fr): box.mux(p)

class Street:
    """A slow move across a real street picture, with an optional big line on top."""
    def __init__(self, l): self.a = Image.open(SHOTS / l["picture"]).convert("RGB"); self.b = Image.open(SHOTS / l["then"]).convert("RGB") if l.get("then") else None; self.l = l; self.z = l.get("zoom", [1, 1.12, .5, .5])
    def frame(self, t, T):
        im = self.a if self.b is None else Image.blend(self.a, self.b, min(1, max(0, (t - .3 * T) / .6)))
        z0, z1, cx, cy = self.z; z = z0 + (z1 - z0) * t / T; w = im.width / z; h = w * (H - BAR) / W
        x, y = (im.width - w) * cx, (im.height - h) * cy; im = im.resize((W, H - BAR), Image.BILINEAR, (x, y, x + w, y + h))
        if self.l.get("big"):
            im = Image.blend(im, Image.new("RGB", im.size, "#14202b"), .62); d = ImageDraw.Draw(im); d.text((130, 330), self.l["big"], "white", F["big"], anchor="ls"); d.multiline_text((134, 380), self.l.get("under", ""), "white", F["mid"], spacing=14)
        if self.l.get("note"): d = ImageDraw.Draw(im); n = d.textlength(self.l["note"], F["small"]); d.rectangle((W - n - 44, H - BAR - 52, W, H - BAR), "#14202b"); d.text((W - n - 22, H - BAR - 26), self.l["note"], "white", F["small"], anchor="lm")
        return im

class App:
    """The real app. Steps are [seconds, what, target]: go, click, key, check, scroll."""
    def __init__(self, page): self.p, self.xy, self.to, self.t0, self.mark = page, [900, 500], None, 0, 0
    def begin(self, l): self.steps = [list(s) for s in l.get("steps", [])]; self.to = None
    def aim(self, sel):
        b = self.p.locator(sel).first.bounding_box(); return [b["x"] + b["width"] / 2, b["y"] + b["height"] / 2]
    def answer(self):
        u = self.p.evaluate("document.querySelector('.shot img').src.split('/').pop()")
        lab = TRUTH.get(u.rsplit(".", 1)[0]) or "-"; self.p.evaluate("""l => { const c = q => document.querySelector(q).click(); if (l.length > 1) c(`[data-pas="${l[1]}"]`); c(`[data-label="${l[0]}"]`); }""", lab); self.p.wait_for_function("u => !(document.querySelector('.shot img')?.src || '').endsWith(u)", arg=u, timeout=5000)
    def frame(self, t, T):
        for s in self.steps:
            if s[1] == "click" and len(s) == 3 and t >= s[0] - .7: s.append(list(self.xy)); s.append(self.aim(s[2]))
            if s[1] == "click" and len(s) == 5 and t < s[0]: q = min(1, max(0, (t - s[0] + .7) / .6)); q = q * q * (3 - 2 * q); self.xy = [a + (b - a) * q for a, b in zip(s[3], s[4])]
        while self.steps and t >= self.steps[0][0]:
            s = self.steps.pop(0)
            if s[1] == "click": self.xy = s[4] if len(s) == 5 else self.aim(s[2]); self.p.mouse.click(*self.xy)
            if s[1] == "go": self.p.evaluate("h => { location.hash = h; }", s[2])
            if s[1] == "check": [self.answer() for _ in range(s[2])]
            if s[1] == "pick": self.p.select_option("#pick", s[2])
            if s[1] == "scroll": self.p.evaluate("y => scrollTo({top: y, behavior: 'instant'})", s[2])
            self.p.wait_for_timeout(60)
        self.p.evaluate("""([x, y]) => { let c = document.getElementById('cur'); if (!c) { c = document.createElement('div'); c.id = 'cur'; c.innerHTML = '<svg width="24" height="30" viewBox="0 0 24 30"><path d="M2 2v22l6-5 4 9 4-2-4-9h8z" fill="#14202b" stroke="#fff" stroke-width="2"/></svg>'; c.style.cssText = 'position:fixed;z-index:9999;pointer-events:none;left:0;top:0'; document.body.append(c); } c.style.transform = `translate(${x}px,${y}px)`; }""", self.xy)
        return Image.open(io.BytesIO(self.p.screenshot(type="jpeg", quality=93))).convert("RGB")

project = tmp / "example"; shutil.copytree(HERE.parent / "src/helmetgauge/demo" if len(sys.argv) < 2 or not Path(sys.argv[-1]).is_dir() else sys.argv[-1], project)
with socket.socket() as s: s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
server = subprocess.Popen([shutil.which("helmetgauge") or str(Path.home() / ".venvs/helmetgauge/bin/helmetgauge"), "open", str(project), "--port", str(port), "--no-browser"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    with sync_playwright() as pw:
        for _ in range(60):
            with socket.socket() as s:
                if not s.connect_ex(("127.0.0.1", port)): break
            time.sleep(.25)
        b = pw.chromium.launch(channel="chrome", headless=True); page = b.new_page(viewport=dict(width=1440, height=720), device_scale_factor=4 / 3)
        page.goto(f"http://127.0.0.1:{port}/"); page.wait_for_timeout(700); app = App(page); start = 0.0
        for l in S["lines"]:
            scene = Street(l) if l.get("picture") else app
            if scene is app: app.begin(l)
            n = round((start + l["len"]) * FPS) - round(start * FPS)
            for k in range(n):
                im = scene.frame(k / FPS, l["len"])
                if DRAFT and k == n * 3 // 4: im.save(tmp / f"mid{S['lines'].index(l):02d}.jpg")
                put(im, l["text"])
            start += l["len"]; print("%5.1f  %s" % (start, l["text"][:70]), flush=True)
        b.close()
finally: server.terminate()
for p in vs.encode(): box.mux(p)
track = np.concatenate([np.pad(l["sound"], (0, max(0, round(l["len"] * RATE) - len(l["sound"])))) for l in S["lines"]]).astype(np.float32); track *= .8 / np.abs(track).max()
for k in range(0, len(track), 1024):
    c = track[k:k + 1024]; fr = av.AudioFrame.from_ndarray(np.ascontiguousarray(c[None]), format="fltp", layout="mono"); fr.sample_rate = RATE; fr.pts = k
    for p in sound.encode(fr): box.mux(p)
for p in sound.encode(): box.mux(p)
box.close(); out = HERE / ("draft.mp4" if DRAFT else "3-HelmetGauge-demo-video.mp4"); shutil.move(name, out)
if DRAFT: (HERE / "draft").mkdir(exist_ok=True); [shutil.move(f, HERE / "draft" / f.name) for f in tmp.glob("mid*.jpg")]
shutil.rmtree(tmp); print(out, round(out.stat().st_size / 1e6, 1), "MB")
