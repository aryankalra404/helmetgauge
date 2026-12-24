"""Make the idea document as a PDF. Every test number comes from data/test*_results.json.
Usage: python submission/build.py   (needs Google Chrome). The deck is made by deck.js."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE, ROOT = Path(__file__).parent, Path(__file__).parents[1]
r5, r6, r7, r8 = (json.load(open(ROOT / f"data/test{k}_results.json")) for k in (5, 6, 7, 8))
s6, s7, s8 = (r["score"] for r in (r6, r7, r8))


def table(head, rows, first=""):
    td = lambda c, k, t: f'<{t}{" class=r" if k else first}>{c}</{t}>'
    return "<table>" + "".join("<tr>" + "".join(td(c, k, t) for k, c in enumerate(r)) + "</tr>" for t, r in [("th", head)] + [("td", r) for r in rows]) + "</table>"


def flow():  # the four steps, and the way back
    out, w, g = [], 27.6, 7.5
    for i, (a, b, fill) in enumerate((("Street video", "phone or camera", "#FFFFFF"), ("1. Find", "AI counts riders", "#E8EFF7"), ("2. Check", "person corrects it", "#E8EFF7"), ("3. Act", "choose the next road", "#E8EFF7"), ("4. Prove", "rose, fell or unclear", "#14294A"))):
        x = i * (w + g) + .3; dark = fill == "#14294A"
        out.append(f'<rect x="{x}" y=".3" width="{w}" height="14" fill="{fill}" stroke="#14294A" stroke-width=".3"/><text x="{x + w / 2}" y="6.3" text-anchor="middle" font-size="3.4" font-weight="700" fill="{"#fff" if dark else "#14294A"}">{a}</text><text x="{x + w / 2}" y="10.9" text-anchor="middle" font-size="2.45" fill="{"#fff" if dark else "#1B2430"}">{b}</text>')
        if i: out.append(f'<path d="M{x - g + .4} 7.3H{x - 1.6}" stroke="#14294A" stroke-width=".4"/><path d="M{x - .5} 7.3l-2 -1.1v2.2z" fill="#14294A"/>')
    a, b = 4 * (w + g) + w / 2, w + g + w / 2
    out.append(f'<path d="M{a} 14.6V20H{b}V16.4" fill="none" stroke="#5B6673" stroke-width=".35" stroke-dasharray="1.2 .8"/><path d="M{b} 14.8l-1.1 2h2.2z" fill="#5B6673"/><text x="{(a + b) / 2}" y="23.6" text-anchor="middle" font-size="2.7" fill="#3F4A57">Count again after the drive</text>')
    return f'<svg viewBox="0 0 {5 * w + 4 * g + .6} 25" role="img" aria-label="Street video, find, check, act, prove, and count again">{"".join(out)}</svg>'


met = lambda ok: "met" if ok else "<b>missed</b>"
off = lambda v: f'{abs(v["off"]):.1f} points off, {met(abs(v["off"]) <= 7)}'
marks = table(("Measure", "Pass mark", "City video", "Night, rain, village", "Police cameras"), (
    ("Riders found", "85 in 100*", f'{s6["all"]["found"]:.0f}, {met(s6["all"]["found"] >= 85)}', f'{s7["all"]["found"]:.0f}, {met(s7["night"]["found"] >= 75 and s7["rain"]["found"] >= 80 and s7["rural"]["found"] >= 85)}', f'{s8["all"]["found"]:.0f}, {met(s8["all"]["found"] >= 85)}'),
    ("Riders judged correctly", "85%", *(f'{v["average"]:.0f}%, {met(v["average"] >= 85)}' for v in (s6["all"], s7["all"], s8["all"]))),
    ("Helmet rate, AI alone", "within 7 points", off(s6["all"]), off(s7["all"]), off(s8["all"])))) + '<p class="n">* For the second test the marks were 75 at night, 80 in rain and 85 on village roads.</p>'
row = lambda n, size, v: (n, size, f'{v["found"]:.0f} in 100', f'{v["helmets"]:.0f}%', f'{v["bare"]:.0f}%', f'{v["average"]:.0f}%')
results = table(("Condition", "Test size", "Riders found", "With helmet, right", "No helmet, right", "Average"), (
    row("City roads by day", "154 two-wheelers", s6["all"]), *(row(n, f'{s7[k]["two_wheelers"]:.0f} two-wheelers', s7[k]) for n, k in (("Night", "night"), ("Rain", "rain"), ("Village roads", "rural"))),
    row("Police cameras at night, Kerala", f'{s8["all"]["photos"]} photos', s8["all"])))
text = dict(flow=flow(), marks=marks, results=results, alone=round(abs(r5["everyone"]["error"]), 1), checked=round(r5["after 100 checks"]["middle_error"], 1))
page = (HERE / "src/idea.html").read_text()
for k, v in text.items(): page = page.replace("{{" + k + "}}", str(v))
chrome = next((c for c in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", shutil.which("google-chrome") or "", shutil.which("chromium") or "") if c and Path(c).exists()), None) or sys.exit("Google Chrome was not found")
f = HERE / "src/_idea.html"; f.write_text(page); out = HERE / "1-HelmetGauge-idea.pdf"
with tempfile.TemporaryDirectory() as t:
    subprocess.run([chrome, "--headless", "--disable-gpu", f"--user-data-dir={t}", "--no-pdf-header-footer", "--virtual-time-budget=4000", f"--print-to-pdf={out}", f.as_uri()], check=True, capture_output=True, timeout=60)
f.unlink(); print(out.name, round(out.stat().st_size / 1e6, 2), "MB")
