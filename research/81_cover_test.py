"""Round 9 (docs/TEST-PLAN.md): people in caps, scarves and turbans, and ordinary riders, on fresh pictures.
usage: 81_cover_test.py pick N M   -> sheets tcb, tcj (N put forward by SigLIP 2, best first) and trb, trj (M drawn at random), for reading by eye with no model answers. b = Bengaluru, j = Jodhpur
       81_cover_test.py more       -> trc, a second random draw from Bengaluru
       81_cover_test.py zoom NAME 1,2,3 OUT   -> bigger views of heads that were hard to read
       81_cover_test.py lock       -> reads local/capr/ans_NAME.txt, writes data/test9_labels.json
       81_cover_test.py final OLD NEW   -> both models (files in local/rider) answer once, then the pictures of rounds 6, 7 and 8 again; refuses to run twice"""
import importlib, json, os, re, sys
import numpy as np
from PIL import Image
S78 = importlib.import_module("78_find_covers"); D = "local/capr/"; OUT = "data/test9_results.json"
def pool():
    """Bengaluru photos nobody used, and the last 35% of the dry Jodhpur drive. In Jodhpur a rider stays in view for a while: one two-wheeler per 6 seconds and size of picture is kept by hand when read."""
    out = []
    for name, f, z in (("b", "val.json", "val.npz"), ("j", "jodhpur_1112.json", "jodhpur_1112.npz")):
        if not os.path.exists(D + z): continue
        R = [r for r in json.load(open(D + f)) if r["h"] >= 140]; s = np.load(D + z)["score"]; assert len(s) == len(R); out.append((R, s, name))
    return out
def zoom(name, nums, out, C=6, L=5, W=310):
    """Bigger views of the heads that were hard to read, still with no model answers. They are cut from the whole photo."""
    order = json.load(open(D + name + ".json")); B = json.load(open(D + "val_boxes.json")); J = {r["who"]: r for r in json.load(open(D + "jodhpur_1112.json"))}; from PIL import ImageDraw
    for a in range(0, len(nums), C * L):
        G = Image.new("RGB", (C * W, L * (W + 14)), "white"); d = ImageDraw.Draw(G)
        for j, i in enumerate(nums[a:a + C * L]):
            r = J.get(order[i]); f, n = order[i].split("/")[1:3] if not r else (0, 0); x, y, w, h = r["box"] if r else B[f][int(n)]; e = max(.5 * h, .8 * w); im = Image.open(D + (r["file"] if r else "img/" + f)).convert("RGB"); X, Y = j % C * W, j // C * (W + 14)
            G.paste(im.crop((int(x + w / 2 - e / 2), int(y - .1 * h), int(x + w / 2 + e / 2), int(y - .1 * h + e))).resize((W - 3, W - 3), Image.LANCZOS), (X, Y + 13)); d.text((X + 2, Y), str(i), fill="black", font_size=12)
        G.save(f"{D}{out}_{a // (C * L)}.jpg", quality=88)
LAB = "data/test9_labels.json"
def lock():
    """One line per two-wheeler: which group, driver, passenger, and who has a cap, scarf or turban. Not sure = ?, and that head is not scored."""
    out = []
    for n in ("tcb", "tcj", "trb", "trc", "trj"):
        if not os.path.exists(f"{D}ans_{n}.txt"): continue
        o = json.load(open(f"{D}{n}.json"))
        for i, a in re.findall(r"(\d+) ([NH?]\*?[NH?]?\*?)(?=[,\n])", open(f"{D}ans_{n}.txt").read()):
            q = re.findall(r"[NH?]\*?", a); out.append(dict(who=o[int(i)], group="covered" if n[1] == "c" else "ordinary", place="Jodhpur" if n[2] == "j" else "Bengaluru", driver=q[0][0], behind=q[1][0] if len(q) > 1 else "?", cover=[w for w, h in zip(("driver", "behind"), q) if "*" in h]))
    assert len({(r["group"], r["who"]) for r in out}) == len(out); json.dump(out, open(LAB, "w"), indent=0); return out
def looks(R):
    """The picture and the box of every two-wheeler."""
    M26 = importlib.import_module("26_make_crops"); B = json.load(open(D + "val_boxes.json")); J = {r["who"]: r for r in json.load(open(D + "jodhpur_1112.json"))} if os.path.exists(D + "jodhpur_1112.json") else {}; out = []
    for r in R:
        if r["place"] == "Jodhpur": out.append((Image.open(D + J[r["who"]]["file"]).convert("RGB"), J[r["who"]]["box"]))
        else: _, f, n = r["who"].split("/"); out.append(M26.cut(Image.open(D + "img/" + f).convert("RGB"), B[f][int(n)]))
    return out
def ask(name, X):
    from helmetgauge.riders import RiderModel, together
    m = RiderModel(f"local/rider/{name}.safetensors"); z = np.concatenate([m(X[a:a + 128]) for a in range(0, len(X), 128)]); return [together([q], m.fit) for q in z]
def share(v): return dict(right=int(sum(v)), of=len(v), percent=round(100 * sum(v) / len(v), 1)) if len(v) else None
def score(P, R):
    """Every known head: is it on the right side of the line?"""
    H = [(r["group"], r[w], w in r["cover"], (p["no_" + w] >= .5) == (r[w] == "N")) for r, p in zip(R, P) for w in ("driver", "behind") if r[w] != "?"]
    f = lambda g, t: share([k for G, l, c, k in H if G == g and t(l, c)]); o = dict(covered=f("covered", lambda l, c: c), bare=f("ordinary", lambda l, c: l == "N"), helmets=f("ordinary", lambda l, c: l == "H"), helmets_put_forward=f("covered", lambda l, c: l == "H"), plain_bare_put_forward=f("covered", lambda l, c: l == "N" and not c))
    o["balanced"] = round(50 * (o["bare"]["right"] / o["bare"]["of"] + o["helmets"]["right"] / o["helmets"]["of"]), 1); return o
def earlier():
    """Rounds 6a, 7 and 8: one picture and box per two-wheeler, and its true letters. In round 8 which of a pair is bare was never checked."""
    J = lambda f: json.load(open(f)); S52 = importlib.import_module("52_run_india_video"); S69 = importlib.import_module("69_police_cameras"); out = []
    where = lambda c: next(f"{S52.D}{p}/{c}" for p in ("FirstFrame_annotate-1", "Fully_annotate") if os.path.exists(f"{S52.D}{p}/{c}/frame0.json"))
    out += [("6", where(r["clip"]) + "/frame0.jpg", r["box"], r["label"]) for r in J("data/test6_labels.json") if r["label"] != "x"]
    out += [("7", f"local/extra/test_frames/{r['clip']}_{r['t']:.2f}.jpg", r["box"], r["label"]) for r in J("data/test7_labels.json") if r["label"] != "x" and r["box"][3] >= 140]
    F = {}; [F.setdefault(r["file"], []).append(r) for r in J(S69.OUT)["rows"] if r["p"]]
    for f, R in F.items():
        for r, g in zip(R, S69.give([r["box"] for r in R], S69.heads(f))[0]):
            if g: out.append(("8", S69.photo(f), r["box"], "".join(h[0] for h in sorted(g, key=lambda h: h[2])[:2])))
    return [r for r in out if set(r[3][:2]) & set("NH")]
def score_earlier(P, E):
    H = []
    for p, (t, _, _, l) in zip(P, E):
        l, q = l[:2], [p["no_driver"], p["no_behind"]]
        if t == "8" and l in ("HN", "NH"): q = sorted(q, reverse=l[0] == "N")
        H += [(t, a, (b >= .5) == (a == "N")) for a, b in zip(l, q) if a in "NH"]
    out = {}
    for t in "678": n, h = (share([k for T, a, k in H if T == t and a == x]) for x in "NH"); out[t] = dict(bare=n, helmets=h, balanced=round(50 * (n["right"] / n["of"] + h["right"] / h["of"]), 1))
    return out
if __name__ == "__main__":
    if sys.argv[1] == "zoom": zoom(sys.argv[2], [int(v) for v in sys.argv[3].split(",")], sys.argv[4]); sys.exit()
    if sys.argv[1] == "more":  # a second random draw, nobody twice, made before any model answered
        R = pool()[0][0]; seen = set(json.load(open(D + "trb.json"))); g = np.random.default_rng(10); rest = [r for r in R if r["who"] not in seen]; S78.sheet([rest[i] for i in g.choice(len(rest), 360, replace=False)], D, "trc")
    if sys.argv[1] == "pick":
        n, g = [int(v) for v in sys.argv[2:4]], np.random.default_rng(9)
        for R, s, name in pool():
            if sys.argv[4:] and name != sys.argv[4]: continue
            I = np.argsort(-s)[:n[0]]; S78.sheet([R[i] for i in I], D, "tc" + name); S78.sheet([R[i] for i in g.choice(len(R), min(n[1], len(R)), replace=False)], D, "tr" + name)
    if sys.argv[1] == "lock":
        import hashlib
        R = lock(); print(len(R), "two-wheelers"); [print(g, p, {k: sum((r[w] + "*" * (w in r["cover"])) == k for r in R if r["group"] == g and r["place"] == p for w in ("driver", "behind")) for k in ("N*", "N", "H")}) for g in ("covered", "ordinary") for p in ("Bengaluru", "Jodhpur")]; print("sha256", hashlib.sha256(open(LAB, "rb").read()).hexdigest())
    if sys.argv[1] == "try":  # does the check on earlier rounds run? only with models that had their turn there
        E = earlier(); X = [(Image.open(f).convert("RGB"), b) for _, f, b, _ in E]; print(len(E), score_earlier(ask(sys.argv[2], X), E))
    if sys.argv[1] == "final":
        if os.path.exists(OUT): sys.exit("this test was already run once")
        old, new = sys.argv[2:4]; R = json.load(open(LAB)); X = looks(R); P = {n: ask(n, X) for n in (old, new)}; T = {n: score(P[n], R) for n in P}; E = earlier(); Y = [(Image.open(f).convert("RGB"), b) for _, f, b, _ in E]; Q = {n: score_earlier(ask(n, Y), E) for n in (old, new)}
        o, n = T[old], T[new]; pc = lambda t, k: 100 * t[k]["right"] / t[k]["of"]
        marks = {"R1 covered heads": bool(pc(n, "covered") >= 75 and pc(n, "covered") - pc(o, "covered") >= 10), "R2 ordinary riders, balanced": n["balanced"] >= o["balanced"] - 2, "R3 ordinary riders, helmets": bool(pc(n, "helmets") >= pc(o, "helmets") - 2), "R4 rounds 6, 7 and 8": all(Q[new][t]["balanced"] >= Q[old][t]["balanced"] - 2 for t in "678")}
        json.dump(dict(old=old, new=new, fresh=T, earlier=Q, marks=marks, replace=all(marks.values()), answers=[dict(who=r["who"], group=r["group"], **{m: [round(P[m][i]["no_driver"], 3), round(P[m][i]["no_behind"], 3)] for m in P}) for i, r in enumerate(R)]), open(OUT, "w"), indent=1)
        for m in (old, new): print(m, json.dumps(T[m])); print("  earlier", json.dumps(Q[m]))
        print(marks, "-> replace" if all(marks.values()) else "-> keep the old model")
