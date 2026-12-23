"""After round 5, so not a test. Why did the computer alone read 7.6 points low, and why was a rise easier to see than before?
-> data/why_india.json"""
import json
import numpy as np
from rises import many, photos, sets
W = lambda a: 100 - 100 * a[:, 1].sum() / a[:, 0].sum()
def wear(U, to, rng):  # leave out vehicles by chance (all heads bare, or all with helmets) until the wearing rate is `to`
    F, A, H = U; bare, want = H[:, 1] > 0, to / 100; k = np.ones(len(F), bool); drop = bare if W(H) / 100 < want else (H[:, 0] > 0) & ~bare
    for i in rng.permutation(np.where(drop)[0]):
        if (W(H[k]) / 100 < want) != (W(H) / 100 < want): break
        k[i] = False
    return F[k], A[k], H[k]
if __name__ == "__main__":
    arr = lambda u: (np.array([x[0] for x in u]), np.array([x[1] for x in u], float), np.array([x[2] for x in u], float)); out = {}
    T = dict(sets(), india5=arr(photos("data/test5_labels.json", "data/test5_predictions.json")))
    for n in ("india2", "india3", "india5"):
        F, A, H = T[n]; r = H[:, 0] > 0
        out[n] = dict(vehicles=len(F), eye=W(H), computer_all=W(A), computer_where_eye_can_tell=W(A[r]), computer_where_eye_cannot=W(A[~r]), share_of_people_eye_cannot=float(100 * A[~r, 0].sum() / A[:, 0].sum()))
        print(n, {k: round(v, 1) for k, v in out[n].items()}, flush=True)
    g = np.random.default_rng(1)
    for n, U, m in (("round 5 photos, 80% wearing", T["india5"], 240), ("round 5 photos thinned to 68%", wear(T["india5"], 68, g), 240), ("round 5 photos, only 120 of them", T["india5"], 120),
                    ("round 2 photos, 68% wearing", T["india2"], 240), ("round 2 photos thinned to 80%", wear(T["india2"], 80, g), 240), ("round 3 photos, 240 drawn", T["india3"], 240)):
        out[n] = many(U, "new", 100, m, runs=1000) | dict(wearing=W(U[2]), vehicles=len(U[0])); print(n, {k: round(v, 1) for k, v in out[n].items()}, flush=True)
    json.dump(out, open("data/why_india.json", "w"), indent=1, default=float)
