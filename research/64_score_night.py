"""How well rider models read helmets on real night photos from Delhi NCR (61, 63), against labels read by eye (data/night_labels.json). Practice, not a final test.
usage: 64_score_night.py score NAME...   -> data/night_practice.json
       64_score_night.py guess NAME      -> local/crops/night_guess.json, and sheets local/pass/ng_N.jpg with the guesses, for correcting by eye"""
import importlib, json, os, sys
import numpy as np, torch
from PIL import Image, ImageDraw, ImageOps
T = importlib.import_module("27_train_rider_model"); R = json.load(open("local/crops/night_boxes.json")); Y = json.load(open("data/night_labels.json"))["labels"]
def ask(name, Q):
    d = torch.load(f"local/rider/{name}.pt", weights_only=True); n = T.Net(d["base"]); n.load_state_dict({k: v.float() if v.is_floating_point() else v for k, v in d["state"].items()}); dev = "cuda" if torch.cuda.is_available() else "mps"; return T.run(n.to(dev), [q | dict(label="-") for q in Q], d["size"], dev)
if __name__ == "__main__":
    if sys.argv[1] == "score":
        Q = [r for r in R if Y.get(r["who"], "-") != "-"]; out = json.load(open("data/night_practice.json")) if os.path.exists("data/night_practice.json") else {}
        for name in sys.argv[2:]:
            P = ask(name, Q); t, p, g = [], [], []
            for r, q in zip(Q, P):
                for a, c in zip((0, 1), Y[r["who"]]):
                    if c in "HN": t.append(c == "N"); p.append(q[3 + a]); g.append(r["group"])
            t, p = np.array(t), np.array(p); s = p > .5; G = {}; [G.setdefault(k, []).append(j) for j, k in enumerate(g)]; G = list(G.values()); rng = np.random.default_rng(0); B = []
            for _ in range(2000):
                j = np.concatenate([G[k] for k in rng.integers(0, len(G), len(G))]); B.append(((s[j][t[j]]).mean() + (~s[j][~t[j]]).mean()) / 2 * 100)
            out[name] = dict(people=len(t), bare=int(t.sum()), drives=len(G), bare_found=round(s[t].mean() * 100, 1), helmets_right=round((~s[~t]).mean() * 100, 1), balanced=round((s[t].mean() + (~s[~t]).mean()) * 50, 1), balanced_range=[round(float(np.percentile(B, q)), 1) for q in (2.5, 97.5)], wearing_by_eye=round((~t).mean() * 100, 1), says=round((1 - p.mean()) * 100, 1), seen_as_ridden=round((P[:, 0] > .5).mean() * 100, 1)); print(name, out[name], flush=True)
        json.dump(out, open("data/night_practice.json", "w"), indent=1)
    else:
        O = json.load(open("local/pass/nr_order.json")); W = {r["who"]: r for r in R}; held = {W[w]["group"] for w in Y if w in W}; Q = [W[w] for w in O if W[w]["group"] not in held]; P = ask(sys.argv[2], Q)
        json.dump([q | dict(soft=[round(float(v), 3) for v in p]) for q, p in zip(Q, P)], open("local/crops/night_guess.json", "w")); L = lambda n, r: "U" if r < .4 else "N" if n > .5 else "H"
        for s in range(0, len(Q), 70):
            G = Image.new("RGB", (10 * 176, 7 * 190), "white"); D = ImageDraw.Draw(G)
            for j, (r, p) in enumerate(zip(Q[s:s + 70], P[s:s + 70])):
                x, y, w, h = r["box"]; im = Image.open("local/crops/night/" + r["file"]).convert("RGB"); e = max(.55 * h, .72 * w); cx = x + w / 2; c = im.crop((int(cx - e / 2), int(y - .06 * h), int(cx + e / 2), int(y - .06 * h + e))).resize((174, 174), Image.LANCZOS)
                c = ImageOps.autocontrast(c, cutoff=(0, 2)).point(lambda v: int(255 * (v / 255) ** .7)); G.paste(c, (j % 10 * 176, j // 10 * 190 + 14)); g = "-" if p[0] < .5 else L(p[3], p[5]) + (L(p[4], p[6]) if p[1] > .5 else ""); D.text((j % 10 * 176 + 2, j // 10 * 190), f"{s + j}  {g}", fill="red" if "N" in g else "black", font_size=13)
            G.save(f"local/pass/ng_{s // 70}.jpg", quality=88)
        print(len(Q), "guessed;", len(R) - len(Q), "kept out")
