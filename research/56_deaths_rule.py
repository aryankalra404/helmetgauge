"""Which way of ranking places finds the ones where helmets could save the most lives? Made-up districts, so the truth is known.
Each has 20 places. Danger per rider differs from place to place (sometimes little, sometimes a lot), helmet rates and traffic differ too,
and the deaths of three years are drawn by chance. The best 3 places are picked by: the death record alone, riders without helmets alone, or both (the app).
Usage: 56_deaths_rule.py   -> data/deaths_rule.json"""
import json
import numpy as np
from helmetgauge.stats import RISK_CUT, Rate, plan
rng, out = np.random.default_rng(7), {}
for name, spread in (("places are alike", .25), ("places differ", .6), ("places differ a lot", 1.0)):
    got = {k: [] for k in ("record", "traffic", "app")}
    for _ in range(400):
        n = 20; flow = rng.lognormal(6.6, .6, n); p = rng.beta(6, 3, n); danger = rng.lognormal(-spread**2 / 2, spread, n)
        m = flow * danger * (1 - RISK_CUT * p); m *= n * 1.5 / m.sum()  # on average 1.5 rider deaths a place in three years
        d = rng.poisson(m); save = m * RISK_CUT * (1 - p) / (1 - RISK_CUT * p); best = np.sort(save)[-3:].sum(); seen = np.clip(p + rng.normal(0, .04, n), .02, .98)
        P = [dict(name=i, rate=Rate(seen[i], 0, 1, .04, 300, 300, 90, 80, "checked"), flow=flow[i], deaths=int(d[i])) for i in range(n)]
        picks = dict(record=np.argsort(-(d + rng.random(n) * .01))[:3], traffic=np.argsort(-flow * (1 - seen))[:3], app=[o["name"] for o in plan(P, 3, draws=600)[:3]])
        for k, v in picks.items(): got[k].append(save[list(v)].sum() / best)
    out[name] = {k: round(float(np.mean(v)) * 100, 1) for k, v in got.items()}; print(name, out[name], flush=True)
json.dump(dict(what="share of the lives that the best 3 of 20 places could save, by how the 3 were picked; made-up districts", districts=400, **out), open("data/deaths_rule.json", "w"), indent=1)
