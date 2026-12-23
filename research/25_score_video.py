"""Score the video count against the labels that came with the Myanmar clips. usage: 25_score_video.py practice|test [WATCHED_FOLDER]
Truth: every labelled motorbike at least 140 pixels high at its best and labelled for half a second or more. Everybody on it counts (children too).
Ours: every followed two-wheeler the app would keep, exactly as the app counts it. The app never sees the labels."""
import importlib, json, os, pickle, re, sys
from collections import Counter, defaultdict
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.stats import spearmanr
from helmetgauge.stats import _picked, check_weights, wearing_rate
from helmetgauge.riders import count_of, people as heads, together
from helmetgauge.track import MIN_HEIGHT, passing
from helmetgauge.vision import NO_HELMET_LINE
T23 = importlib.import_module("23_follow_practice"); C = importlib.import_module("22_myanmar_clips")

def letters(name):
    """DHelmetP1NoHelmet -> ("H", "N"): driver, then everybody else."""
    q = re.findall(r"(D|P\d)(NoHelmet|Helmet)", name); f = {"Helmet": "H", "NoHelmet": "N"}
    return "".join(f[h] for w, h in q if w == "D") + "".join(f[h] for w, h in q if w != "D")
people = lambda l, role=None: (lambda s: np.array([len(s), s.count("N")], float))(l if role is None else l[:1] if role == "driver" else l[1:])

def load(kind, folder):
    """One entry per clip: labelled motorbikes, our two-wheelers, and which of ours is which labelled one."""
    out = []
    for f in sorted(os.listdir(folder)):
        clip = f[:-4]; place = clip.rsplit("_", 1)[0]
        if not f.endswith(".pkl") or place not in (C.PRACTICE if kind == "practice" else C.TEST): continue
        R = pickle.load(open(f"{folder}/{f}", "rb")); L = T23.labels(clip); K = [type("K", (), r) for r in R]; M, ids = T23.pair(K, L)
        name = {g: letters(Counter(l for _, l in d.values()).most_common(1)[0][0]) for g, d in L.items()}
        big = {g for g, d in L.items() if max(b[3] for b, _ in d.values()) >= MIN_HEIGHT and len(d) >= 5}
        a, b = linear_sum_assignment(-M) if M.size else ((), ()); one = {i: ids[j] for i, j in zip(a, b) if M[i, j] >= 3}
        near = [ids[int(m.argmax())] if m.size and m.max() >= 3 else None for m in M]
        out.append(dict(clip=clip, place=place, name=name, big=big, R=R, one=one, near=near))
    return out

FIT = np.tile([1.0, 0.0, 0.0], (7, 1))
def judged(D):
    """The app's own way of putting looks together, with the setting that is inside the app's model file."""
    from safetensors import safe_open
    from helmetgauge.riders import WEIGHTS
    with safe_open(str(WEIGHTS), "np") as f: FIT[:] = json.loads(f.metadata()["fit"])
    for d in D:
        for r in d["R"]: r["j"] = together(r["z"], FIT); r["j"]["ridden"] = passing(r["j"]["ridden"], r["facts"])

def score(D, say=print, draws=200):
    out = {}; P = defaultdict(lambda: np.zeros((3, 2, 2))); N = defaultdict(lambda: np.zeros(2)); again = lost = nobody = 0; hit = []
    for d in D:
        for g in d["big"]:
            for a, role in enumerate((None, "driver", "passenger")): P[d["place"]][a, 0] += people(d["name"][g], role)
            N[d["place"]][0] += 1
        seen = Counter(g for g in d["near"] if g); again += sum(v - 1 for v in seen.values()); byone = {g: i for i, g in d["one"].items()}
        for r, g in zip(d["R"], d["near"]):
            if r["j"] is None: continue
            N[d["place"]][1] += r["j"]["ridden"]; nobody += (g is None) * r["j"]["ridden"]
            for a, role in enumerate((None, "driver", "passenger")): P[d["place"]][a, 1] += count_of(r["j"], role)
        for g in d["big"]:
            lost += g not in seen; l = d["name"][g]
            if len(l) == 1:
                j = d["R"][byone[g]]["j"] if g in byone else None
                hit.append((l, "?" if j is None or j["ridden"] < .5 else "N" if j["no_driver"] > NO_HELMET_LINE else "H"))
    n = sum(N.values()); say(f"clips {len(D)}  motorbikes labelled {n[0]:.0f}, counted {n[1]:.0f} ({n[1] / n[0] - 1:+.1%})  never followed {lost}  followed again {again}  not a labelled one {nobody:.0f}")
    out["count"] = dict(labelled=int(n[0]), counted=round(n[1], 1), never=lost, again=again, unlabelled=round(nobody, 1))
    c = Counter(hit); b, h = c["N", "N"] / max(1, sum(c["N", x] for x in "NH?")), c["H", "H"] / max(1, sum(c["H", x] for x in "NH?"))
    say(f"single riders: bare found {b:.1%}, helmet right {h:.1%}, balanced {(b + h) / 2:.1%}  (n={len(hit)}, missed {sum(v for k, v in c.items() if k[1] == '?')})"); out["single"] = dict(bare=b, helmet=h, balanced=(b + h) / 2, n=len(hit))
    w = lambda x: 100 - 100 * x[1] / max(x[0], 1e-9); all_ = sum(P.values())
    for a, role in enumerate(("everyone", "drivers", "passengers")): say(f"{role:11s} labelled {w(all_[a, 0]):.1f}% of {all_[a, 0, 0]:.0f}   computer {w(all_[a, 1]):.1f}% of {all_[a, 1, 0]:.0f}"); out[role] = dict(labelled=w(all_[a, 0]), computer=w(all_[a, 1]), people=int(all_[a, 0, 0]))
    out["places"] = {}; t, o = [], []
    for p in sorted(P):
        U = [(d["clip"], r["j"], d["name"].get(g, "")) for d in D if d["place"] == p for r, g in zip(d["R"], d["near"]) if r["j"]]
        ai = np.array([count_of(j) for _, j, _ in U]); hu = [tuple(people(l)) for _, _, l in U]; fr = [c for c, _, _ in U]; W = check_weights(ai); truth = w(P[p][0, 0]) / 100; e, inside = [], []
        for s in range(draws):
            r = np.random.default_rng(s); m = min(100, len(U)); q = np.argsort(-np.log(1 - r.random(len(U))) / W)[:m]; H = [None] * len(U)
            for i in q: H[i] = hu[i]
            x = wearing_rate(fr, ai, H, weights=W); e.append(abs(x.rate - truth)); inside.append(x.low <= truth <= x.high)
        out["places"][p] = dict(labelled=100 * truth, computer=w(P[p][0, 1]), motorbikes=int(N[p][0]), counted=round(N[p][1], 1), error_checked=100 * float(np.median(e)), holds=float(np.mean(inside)))
        t.append(100 * truth); o.append(w(P[p][0, 1])); say(f"  {p:14s} bikes {N[p][0]:4.0f} counted {N[p][1]:6.1f} | wearing: labelled {100 * truth:5.1f}  computer {o[-1]:5.1f} ({o[-1] - 100 * truth:+5.1f})  | after 100 checks: middle error {100 * np.median(e):.1f}, range holds {np.mean(inside):.0%}")
    out["middle_place_error"] = float(np.median(np.abs(np.array(t) - o))); out["order"] = float(spearmanr(t, o)[0]) if len(t) > 2 else None
    say(f"places: middle error {out['middle_place_error']:.1f} points, worst {np.abs(np.array(t) - o).max():.1f}, order agreement {out['order']}"); return out

if __name__ == "__main__":
    D = load(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "local/myanmar/watched"); judged(D); r = score(D)
    if sys.argv[1] == "test": json.dump(r, open("data/video_test_results.json", "w"), indent=1)
