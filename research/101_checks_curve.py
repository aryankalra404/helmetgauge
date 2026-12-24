"""For the idea document: how far the helmet rate is from the truth, by how many vehicles a person checks. Worked out after round 5 on its
240 locked Bengaluru photos (model before the final one), so not a new test. -> data/checks_curve.json"""
import json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from helmetgauge import stats as S
from rises import draw, photos, ready
STEPS, RUNS = (30, 50, 75, 100, 150, 200, 300), 1000
def one(m):
    u = photos("data/test5_labels.json", "data/test5_predictions.json"); U = np.array([x[0] for x in u]), np.array([x[1] for x in u], float), np.array([x[2] for x in u], float); D = ready(*U)
    t = 1 - U[2][:, 1].sum() / U[2][:, 0].sum(); both, hand = [], []
    for s in range(RUNS):
        rng = np.random.default_rng(s); both.append(100 * abs(draw(rng, D, "new", m, fixed=D[4]).rate - t))
        c = set(rng.choice(len(u), m, replace=False).tolist()); hand.append(100 * abs(S.wearing_rate(U[0], None, [tuple(h) if i in c else None for i, h in enumerate(U[2])]).rate - t))
    q = lambda e: dict(middle=float(np.median(e)), nine_in_ten=float(np.percentile(e, 90)))
    return dict(checks=m, with_ai=q(both), by_hand_only=q(hand))
if __name__ == "__main__":
    with ProcessPoolExecutor(4) as p: R = list(p.map(one, STEPS))
    json.dump(dict(runs=RUNS, vehicles=len(photos("data/test5_labels.json", "data/test5_predictions.json")), steps=R), open("data/checks_curve.json", "w"), indent=1)
    for r in R: print(r)
