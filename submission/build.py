"""Make the idea document as a PDF. Every test number comes from data/test*_results.json.
Usage: python submission/build.py   (needs Google Chrome). The deck is made by deck.js."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE, ROOT = Path(__file__).parent, Path(__file__).parents[1]
r5, r6, r7, r8 = (json.load(open(ROOT / f"data/test{k}_results.json")) for k in (5, 6, 7, 8))
NAVY, BLUE, GREY, SOFT = "#14294A", "#1F5FA8", "#56616E", "#A9B6C4"


def bars(title, rows, top, unit, w, name):  # flat bars with the number at the end
    h, x = 6.4, name; room = w - x - 13
    out = [f'<text x="0" y="3.4" font-size="3.35" font-weight="700" fill="{NAVY}">{title}</text>']
    for i, (n, v, c) in enumerate(rows):
        y = 6.6 + i * h; b = v / top * room
        out.append(f'<text x="0" y="{y + 3.35}" font-size="3.15" fill="#1B2430">{n}</text><rect x="{x}" y="{y}" width="{b:.2f}" height="4.5" fill="{c}"/>'
                   f'<text x="{x + b + 1.4:.2f}" y="{y + 3.5}" font-size="3.5" font-weight="700" fill="#1B2430">{v:g}{unit}</text>')
    H = 6.6 + len(rows) * h
    return f'<svg viewBox="0 0 {w} {H}" width="{w}mm" height="{H}mm" role="img" aria-label="{title}">{"".join(out)}</svg>'


judged = [("Day", r6["score"]["all"]), ("Night", r7["score"]["night"]), ("Rain", r7["score"]["rain"]), ("Village roads", r7["score"]["rural"]), ("Police cameras", r8["score"]["all"])]
text = dict(judged=bars("Riders judged right", [(n, round(v["average"]), BLUE) for n, v in judged], 100, "%", 102, 27),
            error=bars("Error in helmet rate, points", [("AI alone", round(abs(r5["everyone"]["error"]), 1), SOFT), ("With human check", round(r5["after 100 checks"]["middle_error"], 1), BLUE)], 7.6, "", 69, 29))
page = (HERE / "src/idea.html").read_text()
for k, v in text.items(): page = page.replace("{{" + k + "}}", v)
chrome = next((c for c in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", shutil.which("google-chrome") or "", shutil.which("chromium") or "") if c and Path(c).exists()), None) or sys.exit("Google Chrome was not found")
f = HERE / "src/_idea.html"; f.write_text(page); out = HERE / "1-HelmetGauge-idea.pdf"
with tempfile.TemporaryDirectory() as t:
    subprocess.run([chrome, "--headless", "--disable-gpu", f"--user-data-dir={t}", "--no-pdf-header-footer", "--virtual-time-budget=4000", f"--print-to-pdf={out}", f.as_uri()], check=True, capture_output=True, timeout=60)
f.unlink(); print(out.name, round(out.stat().st_size / 1e6, 2), "MB")
