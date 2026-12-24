"""Pictures for the pitch deck, saved in submission/src/deck. Needs Chrome, and the marked example frames in a folder:
uv run --no-project --with playwright --with pillow python submission/deck_pictures.py FRAMES"""
import json, shutil, socket, subprocess, sys, tempfile, time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent; ROOT = HERE.parent; OUT = HERE / "src/deck"; M = Path(sys.argv[1])
BLUE, RED = "#1f5fa8", "#c2410c"; FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"


def frame(name):
    return Image.open(M / f"{name}_raw.jpg").convert("RGB"), json.load(open(M / f"{name}.json"))


def blur(im, box, r):
    b = tuple(int(t) for t in box); im.paste(im.crop(b).filter(ImageFilter.GaussianBlur(r)), b)


def hide(im, v, heads=(), plate=(0, .66, 1, 1)):
    x, y, w, h = v["box"]; blur(im, (x + plate[0] * w, y + plate[1] * h, min(x + plate[2] * w, im.width), min(y + plate[3] * h, im.height)), 11)
    for a, b in heads:  # faces: a soft round blur
        m = Image.new("L", im.size, 0); X, Y, R = x + a * w, y + b * h, .1 * h; ImageDraw.Draw(m).ellipse([X - R, Y - R, X + R, Y + R], fill=255)
        im.paste(im.filter(ImageFilter.GaussianBlur(7)), (0, 0), m.filter(ImageFilter.GaussianBlur(5)))


def says(v):
    s, L = v["says"], []
    for who, no, there in (("driver", "no_driver", True), ("passenger", "no_behind", v["says"]["two"] >= .5)):
        if there: L.append(((who + ": " if s["two"] >= .5 else "") + ("no helmet" if s[no] > .5 else "helmet"), RED if s[no] > .5 else BLUE))
    return L


def tile(im, vs, crop, name, size=(920, 1080)):
    """Cut out one part and draw the model's own boxes and answers on it, big enough for a slide."""
    k = size[0] / (crop[2] - crop[0]); t = im.crop(crop).resize(size, Image.LANCZOS); d = ImageDraw.Draw(t); f = ImageFont.truetype(FONT, 52)
    for v in vs:
        x, y, w, h = v["box"]; b = [(x - crop[0]) * k, (y - crop[1]) * k, (x + w - crop[0]) * k, (y + h - crop[1]) * k]; L = says(v)
        c = RED if any(q[1] == RED for q in L) else BLUE; b = [max(b[0], 8), max(b[1], 8), min(b[2], size[0] - 8), min(b[3], size[1] - 8)]
        d.rounded_rectangle(b, 14, outline="white", width=13); d.rounded_rectangle(b, 14, outline=c, width=8); at = b[1] - 74 * len(L) - 6
        if at < 8: at = b[3] - 74 * len(L) - 14
        for text, q in L:
            wide = d.textlength(text, font=f) + 36; left = min(max((b[0] + b[2]) / 2 - wide / 2, 8), size[0] - wide - 8)
            d.rounded_rectangle([left, at, left + wide, at + 66], 12, fill=q); d.text((left + 18, at + 3), text, font=f, fill="white"); at += 74
    t.save(OUT / f"{name}.jpg", quality=90)


def pictures():
    look = Image.open(ROOT / "docs/pictures/look.jpg").convert("RGB")
    look.crop((1362, 285, 1721, 706)).resize((920, 1080), Image.LANCZOS).save(OUT / "day.jpg", quality=90)
    im, vs = frame("night_0"); hide(im, vs[0]); tile(im, vs[:1], (840, 640, 1215, 1080), "night")
    for i, n in enumerate(("rain_1", "rain_2", "rain_3")):
        im, vs = frame(n); v = vs[0]; x, y, w, h = v["box"]; hide(im, v, [(.49, .06), (.66, .1)], (.72, .5, 1, .9))
        im.crop((int(x), int(y - 20), int(min(x + w, im.width)), int(min(y + h, im.height)))).save(OUT / f"look{i + 1}.jpg", quality=90)
        if n == "rain_2":
            tile(im, vs[:1], (1250, 390, 1838, 1080), "rain"); wide = im.copy(); d = ImageDraw.Draw(wide)
            d.rounded_rectangle([x, y, x + w, min(y + h, 1072)], 16, outline="white", width=16); d.rounded_rectangle([x, y, x + w, min(y + h, 1072)], 16, outline=RED, width=10)
            wide.crop((700, 340, 1920, 1080)).save(OUT / "frame.jpg", quality=90)
    im, vs = frame("vil_0"); hide(im, vs[0]); tile(im, vs[:1], (870, 270, 1370, 857), "village")
    im, vs = frame("pol_1"); hide(im, vs[0]); tile(im, vs[:1], (780, 0, 1650, 1021), "police")


def india(b):
    I = json.load(open(ROOT / "src/helmetgauge/web/india.json")); W, H = I["size"]
    colour = lambda s: next(c for t, c in ((.8, "#8f1414"), (.6, "#d9361f"), (.4, "#ef8a26"), (0, "#e0b23a")) if round((s["drivers"] + s["passengers"]) / max(s["riders"], 1), 2) >= t)
    dots = lambda f, r: "".join(f'<circle cx="{L[i]}" cy="{L[i + 1]}" r="{r}" fill="{f(s)}"/>' for s in I["states"] for L in s["dots"] for i in range(0, len(L), 2))
    for name, body in (("india_light", f'<path d="{I["outline"]}" fill="#e9edf3"/><path d="{I["borders"]}" fill="none" stroke="#fff" stroke-width="1.6"/>' + dots(colour, 3.1)),
                       ("india_dark", f'<path d="{I["outline"]}" fill="#1d3763"/>' + dots(lambda s: "#ff5a3c", 2.9))):
        p = b.new_page(viewport=dict(width=W, height=H), device_scale_factor=2)
        p.set_content(f'<style>body{{margin:0}}</style><svg width="{W}" height="{H}" viewBox="0 0 {W} {H}">{body}</svg>'); p.screenshot(path=str(OUT / f"{name}.png"), omit_background=True); p.close()


def app(b):
    t = Path(tempfile.mkdtemp()); shutil.copytree(ROOT / "src/helmetgauge/demo", t / "p")
    with socket.socket() as s: s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
    srv = subprocess.Popen([str(Path.home() / ".venvs/helmetgauge/bin/helmetgauge"), "open", str(t / "p"), "--port", str(port), "--no-browser"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            with socket.socket() as s:
                if not s.connect_ex(("127.0.0.1", port)): break
            time.sleep(.25)
        p = b.new_page(viewport=dict(width=860, height=761), device_scale_factor=2)
        for n in ("find", "check", "act", "prove"):
            p.goto(f"http://127.0.0.1:{port}/?{n}#{n}"); p.wait_for_timeout(4500)
            p.add_style_tag(content=".info,.key,.legend,.tools{display:none!important}")
            box = p.evaluate("(() => { const e = [...document.querySelectorAll('.stage')].find(e => e.offsetWidth) || document.querySelector('#map'); const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; })()")
            p.screenshot(path=str(OUT / f"app_{n}.png"), clip=dict(x=box[0], y=box[1], width=box[2], height=min(box[3], 761 - box[1]))); print(n, box)
        p.close()
    finally: srv.terminate(); shutil.rmtree(t)


pictures()
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome", headless=True); india(b); app(b); b.close()

# five equal tiles for the "how it works" slide
from PIL import Image as _I
for n, f, (cx, cy, k) in (("find", "frame.jpg", (.62, .5, 1)), ("follow", "look3.jpg", (.5, .5, 1)), ("judge", "rain.jpg", (.5, .5, 1)), ("person", "app_check.png", (.5, .34, .47)), ("map", "app_find.png", (.45, .56, .8))):
    im = _I.open(f"submission/src/deck/{f}").convert("RGB"); w, h = im.size; r = 210 / 246
    tw, th = (h * r * k, h * k) if w / h > r else (w * k, w / r * k); x, y = min(max(cx * w - tw / 2, 0), w - tw), min(max(cy * h - th / 2, 0), h - th)
    im.crop((int(x), int(y), int(x + tw), int(y + th))).resize((840, 984), _I.LANCZOS).save(f"submission/src/deck/step_{n}.jpg", quality=90)
