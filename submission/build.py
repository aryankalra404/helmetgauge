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
INK, SOFT, LINE, BLUE, RED = "#1B2430", "#55606D", "#D5DBE2", "#1F5FA8", "#C2410C"
MM = 1 / 25.4


def save(f, name): f.savefig(SRC / name, transparent=True); plt.close(f)


def prove():
    """Step 4 of Figure 2: an example of a drive that worked. No numbers, because no drive has been counted yet."""
    f = plt.figure(figsize=(39 * MM, 30 * MM)); a = f.add_axes([.05, .15, .9, .72])
    for x, (b, c), k, n in ((0, (.42, .68), BLUE, "Road with\na drive"), (1.25, (.45, .48), "#8A7A5C", "Similar road,\nno drive")):
        a.plot([x, x + .62], [b, c], color=k, lw=1.6)
        for i, v in enumerate((b, c)): a.plot([x + .62 * i] * 2, [v - .075, v + .075], color=k, lw=.9); a.plot(x + .62 * i, v, "o", color=k if i else "white", mec=k, mew=1.2, ms=5)
        a.text(x + .31, .97, n, ha="center", va="top", fontsize=6.4, color=INK, linespacing=1.15)
        for i, t in enumerate(("before", "after")): a.text(x + .62 * i, .2, t, ha="center", va="center", fontsize=5.8, color=SOFT)
    a.set(xlim=(-.28, 2.15), ylim=(.12, 1)); a.axis("off"); f.text(.5, .055, "example", ha="center", fontsize=5.8, color=SOFT, style="italic"); save(f, "_prove.svg")


def checks():
    """Figure 3: the rate error against the number of human checks."""
    f = plt.figure(figsize=(76 * MM, 47 * MM)); b = f.add_axes([.105, .175, .875, .79])
    m = [s["checks"] for s in curve["steps"]]; ai, hand = ([s[k]["middle"] for s in curve["steps"]] for k in ("with_ai", "by_hand_only")); alone = abs(r5["everyone"]["error"])
    b.axhline(alone, color=SOFT, lw=1, ls=(0, (3, 2))); b.text(303, alone + .16, f"AI with no human check: {alone:.1f}", ha="right", va="bottom")
    b.plot(m, hand, color="#8A7A5C", lw=1.5, marker="o", ms=3.8, mew=0); b.plot(m, ai, color=BLUE, lw=2.2, marker="o", ms=4.6, mew=0)
    k, j = m.index(100), m.index(200); b.text(107, 4.2, "people only"); b.text(212, .32, "AI and people", fontweight="bold", color=BLUE)
    b.annotate(f"{ai[k]:.1f}", (100, ai[k]), (100, ai[k] - .35), ha="center", va="top", fontweight="bold"); b.annotate(f"{hand[j]:.1f}", (200, hand[j]), (200, hand[j] + .3), ha="center", va="bottom")
    b.set(xlim=(18, 306), ylim=(0, 8.8), xticks=(50, 100, 200, 300), yticks=(0, 2, 4, 6)); b.set_xlabel("vehicles checked by a person", labelpad=2); b.set_ylabel("points off the true rate", labelpad=3); b.grid(axis="y", color=LINE, lw=.5); b.set_axisbelow(True); b.tick_params(axis="y", colors=SOFT); b.spines[["top", "right", "left"]].set_visible(False); save(f, "_checks.svg")


def conditions():
    """Figure 4: single riders judged right, by condition."""
    f = plt.figure(figsize=(170 * MM, 47 * MM)); a = f.add_axes([.17, .11, .32, .74])
    R = [("City roads, day", s6["all"], s6["range"], "154 vehicles"), *((n, s7[k], s7[k]["range"], f'{s7[k]["two_wheelers"]:.0f} vehicles') for n, k in (("Night", "night"), ("Rain", "rain"), ("Village roads", "rural"))), ("Police cameras, night", s8["all"], s8["all"]["range"], "341 photos")]
    T, far = a.get_yaxis_transform(), ((1.14, "center", "Average"), (1.51, "center", "Likely range (95%)"), (1.97, "center", "Riders found"), (2.24, "left", "Test size"))
    for i, (n, v, r, size) in enumerate(R):
        y = len(R) - 1 - i; a.plot([v["bare"], v["helmets"]], [y, y], color="#AEB8C4", lw=1.8, zorder=1)
        for k, c, d, ha in (("bare", RED, -1.1, "right"), ("helmets", BLUE, 1.1, "left")): a.scatter([v[k]], [y], s=40, color=c, zorder=3, lw=0); a.text(v[k] + d, y, f"{v[k]:.0f}", ha=ha, va="center")
        for (x, ha, _), t in zip(far, (f'{v["average"]:.0f}%', "{:.0f} to {:.0f}%".format(*r["average"]), f'{v["found"]:.0f} in 100', size)): a.text(x, y, t, transform=T, ha=ha, va="center", fontweight="bold" if x == 1.14 else "normal")
    for x, ha, t in far: a.text(x, 4.95, t, transform=T, ha=ha, va="center", color=SOFT)
    for x, c, t in ((.03, RED, "no helmet"), (.36, BLUE, "helmet")): a.scatter([x], [4.95], s=26, color=c, transform=T, clip_on=False, lw=0); a.text(x + .035, 4.95, t, transform=T, va="center", color=SOFT)
    a.set(ylim=(-.55, 4.5), xlim=(74, 103.5), yticks=range(5), yticklabels=[r[0] for r in R][::-1], xticks=(80, 90, 100), xticklabels=("80%", "90%", "100%")); a.grid(axis="x", color=LINE, lw=.5); a.set_axisbelow(True); a.spines[["top", "right", "left"]].set_visible(False); save(f, "_conditions.svg")


ok = lambda v: abs(v["off"]) <= 7
cell = lambda s, good: [s, bool(good)]
facts = dict(india=f'{load("test7_by_country.json")["India"]["all"]["average"]:.0f}', marks=[["Riders found", "85 in 100*", cell(f'{s6["all"]["found"]:.0f}', s6["all"]["found"] >= 85), cell(f'{s7["all"]["found"]:.0f}', s7["night"]["found"] >= 75 and s7["rain"]["found"] >= 80 and s7["rural"]["found"] >= 85), cell(f'{s8["all"]["found"]:.0f}', s8["all"]["found"] >= 85)],
    ["Judged correctly", "85%", *(cell(f'{v["average"]:.0f}%', v["average"] >= 85) for v in (s6["all"], s7["all"], s8["all"]))],
    ["Rate, AI alone", "7 points", *(cell(f'{abs(v["off"]):.1f} off', ok(v)) for v in (s6["all"], s7["all"], s8["all"]))]],
    alone=f'{abs(r5["everyone"]["error"]):.1f}', checked=f'{r5["after 100 checks"]["middle_error"]:.1f}', rise=f'{r5["new"]["rise_seen"]:.0f}', false=f'{r5["following the advice"]["false_alarms"]:.0f}',
    holds=f'{r5["new"]["range_holds"]:.0f}', hand200=f'{next(s for s in curve["steps"] if s["checks"] == 200)["by_hand_only"]["middle"]:.1f}')
plt.rcParams.update({"font.family": "Arial", "font.size": 7.6, "text.color": INK, "axes.edgecolor": LINE, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": INK, "svg.fonttype": "path", "axes.linewidth": .6, "xtick.major.width": .6, "ytick.major.width": 0})
prove(); checks(); conditions(); (SRC / "_facts.json").write_text(json.dumps(facts))
out = HERE / "1-HelmetGauge-idea.pdf"; typst.compile(str(SRC / "idea.typ"), output=str(out), root=str(HERE))
for p in SRC.glob("_*"): p.unlink()
print(out.name, round(out.stat().st_size / 1e6, 2), "MB")
