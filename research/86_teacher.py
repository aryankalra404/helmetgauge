"""Round 10: a bigger general picture model (SigLIP 2 so400m, 384 px, Apache 2.0) as a teacher. It never runs in the app.
usage: 86_teacher.py feat NAME...   -> local/capr/big_NAME.npz: what the big model sees in every rider of local/crops/NAME.json, the whole rider and the head area
       (NAME "test9" = the used-up pictures of round 9)
       86_teacher.py check [NAME...]   -> taught with heads read by eye, tried on photos it was not taught with (5 parts)
       86_teacher.py rank SIDE         -> local/capr/new_SIDE_rank.json: riders of the new photos, most cap, scarf or turban first, from text only (nothing taught by us)
       86_teacher.py answer NAME...    -> local/capr/ans_big.json: its chance of no helmet for driver and passenger; photos read by eye are answered by a teacher that never saw them"""
import importlib, json, os, sys, time, zlib
import numpy as np
from PIL import Image
D = "local/capr/"; MODEL = "google/siglip2-so400m-patch14-384"
def rows(name):
    if name == "test9":
        S = importlib.import_module("81_cover_test"); L = json.load(open(S.LAB)); V = {r["who"]: r for r in json.load(open(D + "val.json"))} | {r["who"]: r for f in ("jodhpur_1112.json",) for r in json.load(open(D + f))}
        return [dict(who=r["who"], path=D + V[r["who"]]["file"], box=V[r["who"]]["box"]) for r in L]
    return [dict(who=r["who"] + "|" + r["file"], path=f"local/crops/{r.get('src', name)}/{r['file']}", box=r["box"]) for r in json.load(open(f"local/crops/{name}.json"))]
def cuts(r):
    """The whole rider and the head area, as squares."""
    im = Image.open(r["path"]).convert("RGB"); x, y, w, h = r["box"]; e = max(1.1 * h, 1.1 * w); a = im.crop((int(x + w / 2 - e / 2), int(y + h / 2 - e / 2), int(x + w / 2 + e / 2), int(y + h / 2 + e / 2))).resize((384, 384), Image.BICUBIC)
    e = max(.5 * h, .85 * w); return np.stack([np.asarray(a), np.asarray(im.crop((int(x + w / 2 - e / 2), int(y - .08 * h), int(x + w / 2 + e / 2), int(y - .08 * h + e))).resize((384, 384), Image.BICUBIC))])
EYE = ["test9", "capj", "clips", "rainy", "police", "india", "india2", "night_guess", "more3", "more"]
def known(name):
    """Heads read by eye (or by the makers, for the police cameras): key -> group, letters for driver and passenger, who has a covered head."""
    J = lambda f: json.load(open(f)); two = lambda l: (l + "??")[:2].replace("U", "?").replace("-", "?")
    if name == "test9": return {r["who"]: (r["who"].split("/")[1] if r["place"] == "Bengaluru" else "jt" + str(int(r["who"].split("/")[1][1:6]) // 60), r["driver"] + r["behind"], r["cover"]) for r in J("data/test9_labels.json")}
    R, out = J(f"local/crops/{name}.json"), {}
    if name in ("more", "more3", "night_guess"):
        C = {r["who"]: r for r in J("data/cover_labels.json")}; cap = {r["who"]: r["driver"] for r in J("data/cap_labels.json")}; fix = J("data/night_fixes.json")
        for r in R:
            w = r["who"]
            if w in C: out[w + "|" + r["file"]] = (r["group"], C[w]["driver"] + C[w]["behind"], C[w]["cover"])
            elif w in cap: out[w + "|" + r["file"]] = (r["group"], cap[w] + "?", ["driver"] if cap[w] == "N" else [])
            elif w in fix: out[w + "|" + r["file"]] = (r["group"], two(fix[w]), [])
        return out
    return {r["who"] + "|" + r["file"]: (r["group"], two(r["label"]), r.get("cover", [])) for r in R if set(two(r["label"])) & set("NH")}
def load(names):
    """Features and known heads of every named set that is ready."""
    X, Y, G, C, K = [], [], [], [], []
    for n in names:
        if not os.path.exists(f"{D}big_{n}.npz"): continue
        z = np.load(f"{D}big_{n}.npz"); at = {w: i for i, w in enumerate(z["who"])}; k = {w: v for w, v in known(n).items() if w in at}; I = [at[w] for w in k]; X.append(z["z"][I].reshape(len(I), -1).astype(np.float32))
        for w, (g, l, c) in k.items(): Y.append([{"N": 1, "H": 0, "?": -1}[q] for q in l]); G.append(g); C.append([w2 in c for w2 in ("driver", "behind")]); K.append((n, w))
    return np.concatenate(X), np.array(Y), np.array(G), np.array(C), K
def teach(X, Y, C, q, l2, dev="cuda"):
    """A straight line through what the big model sees. Covered heads count more, as they are rare; bare heads and helmets weigh the same."""
    import torch
    I = Y[:, q] >= 0; x = torch.tensor(X[I], device=dev); y = torch.tensor(Y[I, q], device=dev, dtype=torch.float32); w = torch.tensor(np.where(C[I, q], 4.0, 1.0), device=dev, dtype=torch.float32)
    for v in (0, 1): w[y == v] *= .5 * len(y) / w[y == v].sum()
    m, s = x.mean(0), x.std(0) + 1e-6; x = torch.cat([(x - m) / s, torch.ones(len(x), 1, device=dev)], 1).double(); y, w = y.double(), w.double(); a = torch.zeros(x.shape[1], device=dev, dtype=torch.double); r = torch.full_like(a, 2 * l2); r[-1] = 1e-6
    for _ in range(12):  # Newton's method: a few exact steps
        p = torch.sigmoid(x @ a); g = x.T @ (w * (p - y)) / len(y) + r * a; H = (x * (w * (p * (1 - p)).clamp(min=1e-4))[:, None]).T @ x / len(y) + torch.diag(r); d = torch.linalg.solve(H, g); a = a - d
        if d.abs().max() < 1e-5: break
    return lambda Z: torch.sigmoid(((torch.tensor(Z, device=dev) - m) / s).double() @ a[:-1] + a[-1]).cpu().numpy()
def folds(G): return np.array([zlib.crc32(("t" + g).encode()) % 5 for g in G])
if __name__ == "__main__" and sys.argv[1] in ("check", "answer"):
    X, Y, G, C, K = load(EYE if sys.argv[1] == "answer" else sys.argv[2:] or EYE); F = folds(G); best = None
    for l2 in ((.003, .01, .03, .1) if sys.argv[1] == "check" else (float(os.environ.get("L2", .01)),)):
        P = np.full(Y.shape, np.nan)
        for q in (0, 1):
            for f in range(5): P[F == f, q] = teach(X[F != f], Y[F != f], C[F != f], q, l2)(X[F == f])
        ok = (P >= .5) == (Y == 1); s = lambda t: f"{int(ok[t].sum())}/{int(t.sum())} {100 * ok[t].mean():.1f}%" if t.any() else "-"
        for q in (0, 1): col = np.zeros_like(C); col[:, q] = True; print("strength", l2, ("driver", "behind")[q], "covered", s((Y == 1) & C & col), "| bare", s((Y == 1) & ~C & col), "| helmets", s((Y == 0) & col), flush=True)
        for n in EYE: t = np.array([k[0] == n for k in K])[:, None]; print("   ", n, "covered", s((Y == 1) & C & t), "| bare", s((Y == 1) & ~C & t), "| helmets", s((Y == 0) & t)) if t.any() and sys.argv[1] == "check" and l2 == .01 else None
    if sys.argv[1] == "answer":
        full = [teach(X, Y, C, q, l2) for q in (0, 1)]; seen = {k[1]: p for k, p in zip(K, P)}; out = {}
        for n in sys.argv[2:]:
            z = np.load(f"{D}big_{n}.npz"); p = np.stack([f(z["z"].reshape(len(z["z"]), -1).astype(np.float32)) for f in full], 1)
            for w, v in zip(z["who"], p): out[str(w)] = [round(float(b if np.isnan(a) else a), 4) for a, b in zip(seen.get(w, [np.nan] * 2), v)]
        json.dump(out, open(D + "ans_big.json", "w")); print(len(out), "answered")
    sys.exit()
if __name__ == "__main__" and sys.argv[1] == "rank":
    import torch
    from transformers import AutoModel, AutoTokenizer
    S78 = importlib.import_module("78_find_covers"); m = AutoModel.from_pretrained(MODEL, dtype=torch.float16).to("cuda").eval(); T = [t for g in S78.GROUPS.values() for t in g]
    with torch.no_grad(): t = m.get_text_features(**AutoTokenizer.from_pretrained(MODEL)(T, padding="max_length", max_length=64, truncation=True, return_tensors="pt").to("cuda")); t = getattr(t, "pooler_output", t).float(); t = (t / t.norm(dim=-1, keepdim=True)).cpu().numpy()
    z = np.load(D + "big_new.npz"); side = {r["who"] + "|" + r["file"]: r["side"] for r in json.load(open("local/crops/new.json"))}; I = [i for i, w in enumerate(z["who"]) if side[str(w)] == sys.argv[2]]; Q = z["z"][I, 1].astype(np.float32) @ t.T; G, i = {}, 0
    for g, q in S78.GROUPS.items(): G[g] = Q[:, i:i + len(q)]; i += len(q)
    n = lambda v: (v - v.mean(0)) / v.std(0); s = n(G["cover"]).max(1) - .5 * n(G["helmet"]).mean(1) - .25 * n(G["hair"]).mean(1); o = np.argsort(-s); json.dump([[str(z["who"][I[k]]).split("|")[0], round(float(s[k]), 3)] for k in o], open(f"{D}new_{sys.argv[2]}_rank.json", "w")); print(len(I), "ranked"); sys.exit()
if __name__ == "__main__":
    import torch
    from torch.utils.data import DataLoader
    from transformers import AutoModel
    m = AutoModel.from_pretrained(MODEL, dtype=torch.float16).to("cuda").eval()
    class Set(torch.utils.data.Dataset):
        def __init__(s, R): s.R = R
        def __len__(s): return len(s.R)
        def __getitem__(s, i): return torch.from_numpy(cuts(s.R[i]))
    for name in sys.argv[2:]:
        if os.path.exists(f"{D}big_{name}.npz"): continue
        R = rows(name); t0, out = time.time(), []
        with torch.no_grad():
            for k, x in enumerate(DataLoader(Set(R), 32, num_workers=8)):
                b = x.shape[0]; x = x.flatten(0, 1).permute(0, 3, 1, 2).to("cuda").half() / 127.5 - 1; z = m.get_image_features(pixel_values=x); z = getattr(z, "pooler_output", z); out.append(torch.nn.functional.normalize(z.float(), dim=-1).half().cpu().numpy().reshape(b, 2, -1))
                if k % 50 == 0: print(name, k * 32, "of", len(R), round(time.time() - t0), "s", flush=True)
        np.savez(f"{D}big_{name}.npz", who=np.array([r["who"] for r in R]), z=np.concatenate(out)); print(name, "done", round(time.time() - t0), "s", flush=True)
    print("ALLDONE")
