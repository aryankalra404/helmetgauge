"""Round 10 (docs/TEST-PLAN.md): second and last try at caps, scarves and turbans, on photos nobody has opened.
usage: 87_cover_test2.py twins            -> test riders that look the same as a training picture (needs local/capr/big_*.npz) -> local/capr/twins.json
       87_cover_test2.py pick N M         -> sheets t2c (N put forward from text only, best first) and t2r (M drawn at random), no model answers on them
       87_cover_test2.py more 720 480     -> sheets t2d: the next candidates on the same list
       87_cover_test2.py train N [SKIP]   -> sheets n2c: riders of the training part, most covered-looking first
       87_cover_test2.py zoom NAME 1,2 OUT
       87_cover_test2.py lock             -> reads local/capr/ans_t2c.txt, ans_t2d.txt and ans_t2r.txt, writes data/test10_labels.json
       87_cover_test2.py final OLD NEW    -> both answer once, then rounds 6, 7 and 8 again; refuses to run twice"""
import glob, hashlib, importlib, json, math, os, re, sys
import numpy as np
from PIL import Image, ImageDraw
D, N, LAB, OUT = "local/capr/", "local/crops/new/", "data/test10_labels.json", "data/test10_results.json"
S78 = importlib.import_module("78_find_covers"); S81 = importlib.import_module("81_cover_test")
def riders(): return {r["who"]: r for r in json.load(open("local/crops/new.json"))}
def zoom(name, nums, out, C=6, L=5, W=310):
    o, R = json.load(open(D + name + ".json")), riders()
    for a in range(0, len(nums), C * L):
        G = Image.new("RGB", (C * W, L * (W + 14)), "white"); d = ImageDraw.Draw(G)
        for j, i in enumerate(nums[a:a + C * L]):
            r = R[o[i]]; x, y, w, h = r["box"]; e = max(.5 * h, .8 * w); X, Y = j % C * W, j // C * (W + 14); G.paste(Image.open(N + r["file"]).convert("RGB").crop((int(x + w / 2 - e / 2), int(y - .1 * h), int(x + w / 2 + e / 2), int(y - .1 * h + e))).resize((W - 3, W - 3), Image.LANCZOS), (X, Y + 13)); d.text((X + 2, Y), str(i), fill="black", font_size=12)
        G.save(f"{D}{out}_{a // (C * L)}.jpg", quality=88)
def read(name, f=None):
    """My reading of a sheet: N = no helmet, H = helmet, ? = cannot tell; first the driver, then the passenger; * = cap, scarf, veil or turban."""
    o = json.load(open(f"{D}{name}.json")); out = []
    for i, a in re.findall(r"(\d+) ([NH?]\*?[NH?]?\*?)(?=[,\n])", open(D + (f or f"ans_{name}.txt")).read()): q = re.findall(r"[NH?]\*?", a); out.append(dict(who=o[int(i)], driver=q[0][0], behind=q[1][0] if len(q) > 1 else "?", cover=[w for w, h in zip(("driver", "behind"), q) if "*" in h]))
    return out
def luck(fixed, broken):
    """Chance of at least this many fixed if fixing and breaking were equally likely."""
    n = fixed + broken; return sum(math.comb(n, k) for k in range(fixed, n + 1)) / 2 ** n if n else 1.0
if __name__ == "__main__":
    do = sys.argv[1]
    if do == "twins":
        import torch
        z = np.load(D + "big_new.npz"); R = riders(); side = np.array([R[str(w).split("|")[0]]["side"] for w in z["who"]]); f = lambda q: torch.nn.functional.normalize(torch.tensor(q.reshape(len(q), -1).astype(np.float32), device="cuda"), dim=1); T = [(z["who"][side == "train"], f(z["z"][side == "train"]))]
        for p in sorted(glob.glob(D + "big_*.npz")):
            if "new" not in p: q = np.load(p); T.append((q["who"], f(q["z"])))
        A, names = torch.cat([t[1] for t in T]), np.concatenate([t[0] for t in T]); W = z["who"][side == "test"]; s, i = (f(z["z"][side == "test"]) @ A.T).max(1); s, i = s.cpu().numpy(), i.cpu().numpy()
        json.dump({str(w).split("|")[0]: [round(float(a), 4), str(names[b])] for w, a, b in zip(W, s, i)}, open(D + "twins.json", "w")); print(len(W), "test riders; how alike the nearest training picture is:", np.percentile(s, [1, 25, 50, 75, 95, 99, 100]).round(3), {c: int((s >= c).sum()) for c in (.9, .93, .95, .97, .98)})
    if do == "pick":
        R, tw = riders(), json.load(open(D + "twins.json")); cut = float(os.environ.get("TWIN", .95)); ok = lambda w: tw[w][0] < cut; n, m = int(sys.argv[2]), int(sys.argv[3]); C = [w for w, _ in json.load(open(D + "new_test_rank.json")) if ok(w)][:n]; A = sorted(w for w, r in R.items() if r["side"] == "test" and ok(w))
        S78.sheet([dict(R[w], file="../crops/new/" + R[w]["file"]) for w in C], D, "t2c"); S78.sheet([dict(R[A[i]], file="../crops/new/" + R[A[i]]["file"]) for i in np.random.default_rng(1010).choice(len(A), m, replace=False)], D, "t2r")
    if do == "more":
        R, tw = riders(), json.load(open(D + "twins.json")); a, n = int(sys.argv[2]), int(sys.argv[3]); C = [w for w, _ in json.load(open(D + "new_test_rank.json")) if tw[w][0] < .95]; assert C[:a] == json.load(open(D + "t2c.json"))[:a]; C = C[a:a + n]; S78.sheet([dict(R[w], file="../crops/new/" + R[w]["file"]) for w in C], D, "t2d"); print(len(C))
    if do == "train":
        R = riders(); a = int(sys.argv[3]) if len(sys.argv) > 3 else 0; C = [w for w, _ in json.load(open(D + "new_train_rank.json"))][a:a + int(sys.argv[2])]; S78.sheet([dict(R[w], file="../crops/new/" + R[w]["file"]) for w in C], D, "n2c" + (str(a) if a else ""))
    if do == "zoom": zoom(sys.argv[2], [int(v) for v in sys.argv[3].split(",")], sys.argv[4])
    if do == "lock":
        if os.path.exists(OUT): sys.exit("already tested")
        Q = [dict(q, group=g) for n, g in (("t2c", "covered"), ("t2d", "covered"), ("t2r", "ordinary")) for q in read(n)]; assert len({(q["group"], q["who"]) for q in Q}) == len(Q)
        F = {q["who"]: q for q in read("t2c", "first_t2c.txt")}; [q.update(second=[w for w in ("driver", "behind") if q[w] != "?" and F.get(q["who"], {}).get(w, "?") == "?"]) for q in Q if q["who"] in set(json.load(open(D + "t2c.json"))) and q["group"] == "covered"]; json.dump(Q, open(LAB, "w"), indent=0); print("covered heads only the second person decided:", sum(w in q["cover"] for q in Q for w in q.get("second", [])))
        for g in ("covered", "ordinary"): print(g, {k: sum((q[w] + "*" * (w in q["cover"])) == k for q in Q if q["group"] == g for w in ("driver", "behind")) for k in ("N*", "N", "H")})
        print(len(Q), "two-wheelers, sha256", hashlib.sha256(open(LAB, "rb").read()).hexdigest())
    if do == "final":
        if os.path.exists(OUT): sys.exit("this test was already run once")
        old, new = sys.argv[2:4]; Q, R = json.load(open(LAB)), riders(); X = [(Image.open(N + R[q["who"]]["file"]).convert("RGB"), R[q["who"]]["box"]) for q in Q]; P = {n: S81.ask(n, X) for n in (old, new)}; T = {n: S81.score(P[n], Q) for n in P}
        E = S81.earlier(); Y = [(Image.open(f).convert("RGB"), b) for _, f, b, _ in E]; Z = {n: S81.score_earlier(S81.ask(n, Y), E) for n in P}; o, n = T[old], T[new]; pc = lambda t, k: 100 * t[k]["right"] / t[k]["of"]
        ok = [[P[m][i]["no_" + w] >= .5 for m in (old, new)] for i, q in enumerate(Q) if q["group"] == "covered" for w in q["cover"]]; fixed, broken = sum(b and not a for a, b in ok), sum(a and not b for a, b in ok); p = luck(fixed, broken); enough = o["covered"]["of"] >= 40
        marks = {"S1 covered heads": bool(enough and pc(n, "covered") >= 85 and pc(n, "covered") - pc(o, "covered") >= 6 and p < .05), "S2 ordinary riders, balanced": n["balanced"] >= o["balanced"] - 2, "S3 ordinary riders, helmets": bool(pc(n, "helmets") >= pc(o, "helmets") - 2), "S4 rounds 6, 7 and 8": all(Z[new][t]["balanced"] >= Z[old][t]["balanced"] - 2 for t in "678")}
        both = [(P[old][i]["no_" + w] >= .5, P[new][i]["no_" + w] >= .5) for i, q in enumerate(Q) if q["group"] == "covered" for w in q["cover"] if w not in q.get("second", [])]; sure = dict(of=len(both), old=sum(a for a, _ in both), new=sum(b for _, b in both)); print("without the heads only the second person decided:", sure)
        json.dump(dict(old=old, new=new, sure=sure, fresh=T, fixed=fixed, broken=broken, luck=round(p, 4), enough=enough, earlier=Z, marks=marks, replace=all(marks.values()), answers=[dict(who=q["who"], group=q["group"], **{m: [round(P[m][i]["no_driver"], 3), round(P[m][i]["no_behind"], 3)] for m in P}) for i, q in enumerate(Q)]), open(OUT, "w"), indent=1)
        for m in (old, new): print(m, json.dumps(T[m])); print("  earlier", json.dumps(Z[m]))
        print("covered heads fixed", fixed, "broken", broken, "chance of luck", round(p, 4)); print(marks, "-> replace" if all(marks.values()) else "-> keep the old model")
