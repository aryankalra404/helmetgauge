"""Make the idea document as a PDF. Every test number comes from data/*.json, and the words are in src/idea.typ.
Usage: uv run --no-project --with typst --with matplotlib python submission/build.py   (the deck is made by deck.js)"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import typst

HERE, ROOT = Path(__file__).parent, Path(__file__).parents[1]
SRC, load = HERE / "src", lambda f: json.load(open(ROOT / "data" / f))
r5, curve = load("test5_results.json"), load("checks_curve.json")
s6, s7, s8 = (load(f"test{k}_results.json")["score"] for k in (6, 7, 8))
INK, SOFT, LINE, NAVY, BLUE, RED, PALE = "#1B2430", "#55606D", "#D5DBE2", "#14294A", "#1F5FA8", "#C2410C", "#EAF0F8"
MM = 1 / 25.4


def flow():
    """Figure 2: what the computer does, what people do, and the way back after a drive."""
    W, H, out = 180, 56, []
    t = lambda x, y, s, size=2.5, w=400, c=INK, a="middle": out.append(f'<text x="{x}" y="{y}" text-anchor="{a}" font-size="{size}" font-weight="{w}" fill="{c}">{s}</text>')
    def box(x, y, w, h, head, lines, fill="#fff", edge=NAVY, ink=NAVY, sub=INK):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="1" fill="{fill}" stroke="{edge}" stroke-width=".3"/>')
        top = y + h / 2 - (len(lines) * 3.1) / 2 + .9
        t(x + w / 2, top, head, 2.85, 700, ink)
        for i, s in enumerate(lines): t(x + w / 2, top + 3.4 + 3.05 * i, s, 2.35, c=sub)
    def arrow(pts, c=NAVY, dash=""):
        (x0, y0), (x1, y1) = pts[-2:]; dx, dy = (x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0)
        P = pts[:-1] + [(x1 - 1.6 * dx, y1 - 1.6 * dy)]
        out.append(f'<path d="M{" L".join(f"{a} {b}" for a, b in P)}" fill="none" stroke="{c}" stroke-width=".38"{dash and " stroke-dasharray=" + chr(34) + dash + chr(34)}/>')
        out.append(f'<path d="M{x1} {y1} L{x1 - 2 * dx - 1.05 * dy} {y1 - 2 * dy - 1.05 * dx} L{x1 - 2 * dx + 1.05 * dy} {y1 - 2 * dy + 1.05 * dx}Z" fill="{c}"/>')
    out.append(f'<rect x="0" y="6.5" width="{W}" height="22" fill="{PALE}"/><rect x="0" y="31.5" width="{W}" height="17.5" fill="#F6F3EE"/>')
    t(1.6, 10.2, "COMPUTER", 2.1, 700, SOFT, "start"); t(1.6, 47, "PEOPLE", 2.1, 700, SOFT, "start")
    X = [3, 29, 55, 81, 107.5, 134, 158.5]; w, y, h = 21, 12, 14
    for x0, x1, s in ((29, 102, "1  FIND"), (107.5, 128.5, "2  CHECK"), (134, 153, "3  ACT"), (158.5, 178.5, "4  PROVE")):
        out.append(f'<path d="M{x0} 5.6V4.3H{x1}V5.6" fill="none" stroke="{NAVY}" stroke-width=".3"/>'); t((x0 + x1) / 2, 3, s, 2.6, 700, NAVY)
    box(X[0], y, 21, h, "Street video", ["phone or camera"])
    box(X[1], y, 21, h, "Find", ["YOLO11 marks", "two-wheelers"])
    box(X[2], y, 21, h, "Follow", ["each one is", "counted once"])
    box(X[3], y, 21, h, "Judge", ["DINOv2: driver", "and passenger"])
    box(X[4], y, 21, h, "Correct", ["helmet rate", "with a range"], NAVY, ink="#fff", sub="#fff")
    box(X[5], y, 19, h, "Rank roads", ["lives a drive", "could save"])
    box(X[6], y, 20, h, "Compare", ["with a road that", "had no drive"])
    for a, b, wa in ((0, 1, 21), (1, 2, 21), (2, 3, 21), (3, 4, 21), (4, 5, 21), (5, 6, 19)): arrow([(X[a] + wa, y + h / 2), (X[b], y + h / 2)])
    box(X[0], 34, 21, 10, "Film", ["about 30 minutes"], edge="#8A7A5C")
    box(X[4] - 2, 34, 25, 10, "Check a sample", ["AI answers hidden"], edge="#8A7A5C")
    box(X[5], 34, 19, 10, "Helmet drive", ["by the police"], edge="#8A7A5C")
    box(X[6], 34, 20, 10, "Decide", ["keep, move, stop"], edge="#8A7A5C")
    arrow([(X[0] + 10.5, 34), (X[0] + 10.5, y + h)]); arrow([(X[4] + 10.5, 34), (X[4] + 10.5, y + h)]); arrow([(X[5] + 9.5, y + h), (X[5] + 9.5, 34)]); arrow([(X[6] + 10, y + h), (X[6] + 10, 34)])
    arrow([(X[5] + 9.5, 44), (X[5] + 9.5, 53), (X[0] + 10.5, 53), (X[0] + 10.5, 44)], SOFT, "1.3 .9")
    out.append('<rect x="55" y="51" width="50" height="4" fill="#fff"/>'); t(80, 54, "count the same road again after the drive", 2.5, c=SOFT)
    (SRC / "_flow.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Arial">{"".join(out)}</svg>')


def charts():
    """Figure 3: single riders by condition, and the rate error against the number of human checks."""
    plt.rcParams.update({"font.family": "Arial", "font.size": 7.2, "text.color": INK, "axes.edgecolor": LINE, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": INK, "svg.fonttype": "path", "axes.linewidth": .6, "xtick.major.width": .6, "ytick.major.width": 0})
    f = plt.figure(figsize=(170 * MM, 52 * MM))
    a, b = f.add_axes([.125, .17, .235, .65]), f.add_axes([.7, .17, .295, .7])
    R = [("City roads, day", s6["all"], "154 vehicles"), ("Night", s7["night"], "109 vehicles"), ("Rain", s7["rain"], "43 vehicles"), ("Village roads", s7["rural"], "22 vehicles"), ("Police cameras,\nnight, Kerala", s8["all"], "341 photos")]
    for i, (n, v, size) in enumerate(R):
        y = len(R) - 1 - i
        a.plot([v["bare"], v["helmets"]], [y, y], color="#AEB8C4", lw=1.6, solid_capstyle="round", zorder=1)
        a.scatter([v["bare"]], [y], s=34, color=RED, zorder=3, lw=0); a.scatter([v["helmets"]], [y], s=34, color=BLUE, zorder=3, lw=0)
        a.text(v["bare"] - 1.4, y, f'{v["bare"]:.0f}', ha="right", va="center", fontsize=7); a.text(v["helmets"] + 1.4, y, f'{v["helmets"]:.0f}', ha="left", va="center", fontsize=7)
        for x, s, w in ((1.27, f'{v["average"]:.0f}%', "bold"), (1.63, f'{v["found"]:.0f} in 100', "normal"), (1.71, size, "normal")):
            a.text(x, y, s, transform=a.get_yaxis_transform(), ha="left" if x == 1.71 else "right", va="center", fontsize=7, fontweight=w, color=SOFT if x == 1.71 else INK)
    for x, s, ha in ((1.27, "Average", "right"), (1.63, "Found", "right"), (1.71, "Test size", "left")): a.text(x, 1.03, s, transform=a.transAxes, ha=ha, va="bottom", fontsize=6.6, color=SOFT)
    a.set(ylim=(-.6, 4.6), xlim=(72, 104), yticks=range(5), yticklabels=[r[0] for r in R][::-1], xticks=(80, 90, 100), xticklabels=("80%", "90%", "100%"))
    a.scatter([.02], [1.075], s=22, color=RED, transform=a.transAxes, clip_on=False, lw=0); a.text(.06, 1.03, "no helmet", transform=a.transAxes, fontsize=6.6, va="bottom")
    a.scatter([.45], [1.075], s=22, color=BLUE, transform=a.transAxes, clip_on=False, lw=0); a.text(.49, 1.03, "helmet", transform=a.transAxes, fontsize=6.6, va="bottom")
    a.grid(axis="x", color=LINE, lw=.5); a.set_axisbelow(True)
    m = [s["checks"] for s in curve["steps"]]; ai, hand = ([s[k]["middle"] for s in curve["steps"]] for k in ("with_ai", "by_hand_only"))
    alone = abs(r5["everyone"]["error"])
    b.axhline(alone, color=SOFT, lw=1, ls=(0, (3, 2))); b.text(303, alone + .18, f"AI with no human check: {alone:.1f}", ha="right", va="bottom", fontsize=7)
    b.plot(m, hand, color="#8A7A5C", lw=1.5, marker="o", ms=3.6, mew=0); b.plot(m, ai, color=BLUE, lw=2, marker="o", ms=4.2, mew=0)
    b.text(112, 4.25, "people only", fontsize=7); b.text(112, .32, "AI and people", fontsize=7, fontweight="bold")
    k = m.index(100); b.annotate(f"{ai[k]:.1f} after\n100 checks", (100, ai[k]), (26, .3), fontsize=7, va="bottom", arrowprops=dict(arrowstyle="-", color=SOFT, lw=.6, shrinkB=3))
    b.set(xlim=(20, 306), ylim=(0, 8.9), xticks=(50, 100, 200, 300), yticks=(0, 2, 4, 6)); b.set_xlabel("vehicles checked by a person", fontsize=7, labelpad=2); b.set_ylabel("points off the true rate", fontsize=7, labelpad=3); b.grid(axis="y", color=LINE, lw=.5); b.set_axisbelow(True); b.tick_params(axis="y", colors=SOFT)
    for x in (a, b): x.spines[["top", "right", "left"]].set_visible(False)
    f.text(0, .945, "(a)  Riders judged correctly", fontsize=7.8, fontweight="bold", color=NAVY); f.text(.655, .945, "(b)  A small check fixes the count", fontsize=7.8, fontweight="bold", color=NAVY)
    f.savefig(SRC / "_charts.svg", transparent=True); plt.close(f)


ok = lambda v: abs(v["off"]) <= 7
cell = lambda s, good: [s, bool(good)]
facts = dict(marks=[["Riders found", "85 in 100*", cell(f'{s6["all"]["found"]:.0f}', s6["all"]["found"] >= 85), cell(f'{s7["all"]["found"]:.0f}', s7["night"]["found"] >= 75 and s7["rain"]["found"] >= 80 and s7["rural"]["found"] >= 85), cell(f'{s8["all"]["found"]:.0f}', s8["all"]["found"] >= 85)],
    ["Judged correctly", "85%", *(cell(f'{v["average"]:.0f}%', v["average"] >= 85) for v in (s6["all"], s7["all"], s8["all"]))],
    ["Rate, AI alone", "7 points", *(cell(f'{abs(v["off"]):.1f} off', ok(v)) for v in (s6["all"], s7["all"], s8["all"]))]],
    alone=f'{abs(r5["everyone"]["error"]):.1f}', checked=f'{r5["after 100 checks"]["middle_error"]:.1f}', rise=f'{r5["new"]["rise_seen"]:.0f}', false=f'{r5["following the advice"]["false_alarms"]:.0f}',
    holds=f'{r5["new"]["range_holds"]:.0f}', hand200=f'{next(s for s in curve["steps"] if s["checks"] == 200)["by_hand_only"]["middle"]:.1f}')
flow(); charts(); (SRC / "_facts.json").write_text(json.dumps(facts))
out = HERE / "1-HelmetGauge-idea.pdf"; typst.compile(str(SRC / "idea.typ"), output=str(out), root=str(HERE))
for p in SRC.glob("_*"): p.unlink()
print(out.name, round(out.stat().st_size / 1e6, 2), "MB")
