"""Old model against a newer one, on used-up clips and photos that the newer one was not trained on. Not a test.
usage: 47_compare_models.py look NAME PLACES   (runs a model on the saved looks -> local/rider/look_NAME.pkl)
       47_compare_models.py say NAME NAME      (compares them)"""
import importlib, json, os, pickle, sys
import numpy as np
from PIL import Image
from helmetgauge.riders import RiderModel, count_of, together
from helmetgauge.track import passing
from helmetgauge.vision import NO_HELMET_LINE
from rises import hn, iou, many
S25 = importlib.import_module("25_score_video"); C = S25.C; T27 = importlib.import_module("27_train_rider_model")
P5 = "data/test5_labels.json", "data/test5_predictions.json"

def look(name, places):
    path = "src/helmetgauge/riders.safetensors" if name == "old" else f"local/rider/{name}.safetensors"
    if name != "old":
        M = importlib.import_module("28_pack_rider_model"); f = f"local/rider/{name}_fit.json"; M.pack(name, np.array(json.load(open(f))) if os.path.exists(f) else np.tile([1.0, 0, 0], (7, 1)), path)
    m = RiderModel(path); out = dict(fit=m.fit, video={}, photos={})
    for d in ("test_final", "test_rise"):
        for f in sorted(os.listdir(C.D + d)):
            c = f[:-4]
            if not f.endswith(".pkl") or not c.startswith(tuple(places)): continue
            R = pickle.load(open(f"{C.D}{d}/{f}", "rb")); F = sorted(os.listdir(f"{C.D}clips/{c}")); im = {}; Q = []
            for r in R:
                at = {round(t * 10): b for t, b in zip(r["times"], r["boxes"])}
                for t, _ in r["looks"]: i = round(t * 10); im.setdefault(i, None); im[i] = im[i] or Image.open(f"{C.D}clips/{c}/{F[i]}").convert("RGB"); Q.append((im[i], at[i]))
            z = m(Q); a = 0
            for r in R: r["old_z"] = r["z"]; r["z"] = z[a:a + len(r["looks"])]; a += len(r["looks"])
            out["video"][d + "/" + c] = R
    if "round5" in places:
        for f, V in json.load(open(P5[1])).items(): im = Image.open("local/img/" + f).convert("RGB"); out["photos"][f] = m([(im, v["box"]) for v in V])
    pickle.dump(out, open(f"local/rider/look_{name}.pkl", "wb")); print(name, len(out["video"]), "clips", len(out["photos"]), "photos")

def units(o, fit):
    """place -> rows of (group, what the model says, label or None)"""
    U = {}; V5 = json.load(open(P5[1])); lab = json.load(open(P5[0]))
    for f, z in o["photos"].items():
        R = [r for r in lab if r["frame"] == f]; u, w = {}, set()
        for s, i, j in sorted(((iou(r["box"], v["box"]), i, j) for i, r in enumerate(R) for j, v in enumerate(V5[f])), reverse=True):
            if s >= .5 and j not in u and i not in w: u[j] = R[i]["label"]; w.add(i)
        for j, q in enumerate(z): U.setdefault("India round 5", []).append((f, together(q, fit), u.get(j)))
    for k, R in o["video"].items():
        c = k.split("/")[1]; L = S25.T23.labels(c); K = [type("K", (), r) for r in R]; M, ids = S25.T23.pair(K, L)
        name = {g: S25.letters(S25.Counter(l for _, l in d.values()).most_common(1)[0][0]) for g, d in L.items()}
        for r, m in zip(R, M): j = together(r["z"], fit); j["ridden"] = passing(j["ridden"], r["facts"]); U.setdefault(c.rsplit("_", 1)[0], []).append((c, j, name[ids[int(m.argmax())]] if m.size and m.max() >= 3 else "-"))
    return U

def say(names):
    from sklearn.metrics import roc_auc_score
    res = {}
    for n in names:
        o = pickle.load(open(f"local/rider/look_{n}.pkl", "rb")); U = units(o, o["fit"]); print("==", n)
        for p, X in sorted(U.items()):
            A = np.array([count_of(j) for _, j, _ in X]); H = np.array([hn(l or "") for _, _, l in X], float); w = lambda q: 100 - 100 * q[:, 1].sum() / q[:, 0].sum(); one = [(l, j["no_driver"], j["ridden"]) for _, j, l in X if l in ("H", "N")]; y = np.array([l == "N" for l, _, _ in one]); q = np.array([x for _, x, _ in one])
            ok = np.array([r >= .5 for *_, r in one]); b, h = (ok & (q > NO_HELMET_LINE))[y].mean() if y.any() else np.nan, (ok & (q <= NO_HELMET_LINE))[~y].mean(); r = H[:, 0] > 0; g = np.corrcoef(A[:, 1] - (1 - w(H) / 100) * A[:, 0], H[:, 1] - (1 - w(H) / 100) * H[:, 0])[0, 1]
            res[n, p] = dict(true=w(H), says=w(A), off=w(A) - w(H), off_where_known=w(A[r]) - w(H), bare=100 * b, helmet=100 * h, auc=roc_auc_score(y, q) if y.any() else np.nan, agrees=g)
            print(f"{p:16s}", {k: round(float(v), 3 if k in ("auc", "agrees") else 1) for k, v in res[n, p].items()})
        F = np.array([c for X in U.values() for c, _, _ in X]); A = np.array([count_of(j) for X in U.values() for _, j, _ in X]); H = np.array([hn(l or "") for X in U.values() for _, _, l in X], float); v = np.array([not f.endswith(".png") for f in F])
        for q, m in (("video", v), ("photos", ~v)):
            if m.any(): print(q, "100 checks:", {k: round(x, 2) for k, x in many((F[m], A[m], H[m]), "new", 100, 120 if q == "video" else 240, runs=1000).items()}, flush=True)

if __name__ == "__main__": look(sys.argv[2], sys.argv[3].split(",")) if sys.argv[1] == "look" else say(sys.argv[2:])
