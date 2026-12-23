"""Worked out AFTER round 2, so not a test and without a pass mark: how often is a true 15-point rise seen when people
check more than 100 vehicles per survey? Same sums as T4 and T5. Usage: 20_more_checks.py  -> data/more_checks.json"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
src = open("research/15_score_fresh_test.py").read()
head, tail = src.split("# T1\n")[0], src[src.index("# T3 to T5"):src.index("e, hit, hand = [], 0, []")]
mid = src[src.index("idx = {f:"):src.index("v0 = [compare")]; rise = src[src.index("def rate_if"):src.index("P = [(draw(), draw(drop))")]
def one(m):
    g = {}; sys.argv = ["x", "1000"]; res = {}
    exec(head + tail + mid.replace("UH[ii], 100)", f"UH[ii], {m})") + rise, g)
    d, dr, c = g["draw"], g["drop"], g["compare"]
    return dict(checked=m, rise_seen=round(100 * sum(c(d()[0], d(dr)[0])["verdict"] == "rose" for _ in range(1000)) / 1000, 1),
                false_alarms=round(100 * sum(c(d()[0], d()[0])["verdict"] != "too small to tell" for _ in range(1000)) / 1000, 1))
if __name__ == "__main__":
    with ProcessPoolExecutor(4) as p: r = list(p.map(one, (100, 150, 200, 300)))
    json.dump(r, open("data/more_checks.json", "w"), indent=0); print(*r, sep="\n")
