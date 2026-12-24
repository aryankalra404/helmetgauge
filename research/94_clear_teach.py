"""Sharp daytime riders for teaching: the readings of the practice side of 93 that are not used for practice. -> local/crops/clear/, clear.json and data/clear_teach.json
Left out: pictures with a practice rider in them, and riders that look the same as a practice rider (SigLIP 2, likeness above SAME)."""
import importlib, json, os, re
import numpy as np, torch
from PIL import Image
SAME = .93; C, D = importlib.import_module("93_clear_riders"), "local/clear/"; F78 = importlib.import_module("78_find_covers")
def answers(f):
    for t in open(D + f).read().replace("\n", " ").split(","):
        if t.strip(): i, l = t.split(); q = re.findall(r"H|N\*|N|\?", l); assert "".join(q) == l and len(q) < 3, t; yield int(i), q
def looks(R):
    from transformers import AutoModel, AutoProcessor
    N, dev = "google/siglip2-base-patch16-224", "mps" if torch.backends.mps.is_available() else "cpu"; m, pr = AutoModel.from_pretrained(N).to(dev).eval(), AutoProcessor.from_pretrained(N); E = []
    with torch.no_grad():
        for a in range(0, len(R), 64): v = m.get_image_features(**pr(images=[F78.top(Image.open(D + "frames/" + r["frame"]).convert("RGB"), r["box"]) for r in R[a:a + 64]], return_tensors="pt").to(dev)); E.append((v if torch.is_tensor(v) else v.pooler_output).float().cpu().numpy())
    E = np.concatenate(E); return E / np.linalg.norm(E, axis=1, keepdims=True)
def cut(A, name):
    """Small pictures around each two-wheeler, box 320 pixels high at most."""
    os.makedirs(f"local/crops/{name}", exist_ok=True); out = []
    for n, r in enumerate(A):
        im = Image.open(D + "frames/" + r["frame"]).convert("RGB"); x, y, w, h = r["box"]; b = [int(max(0, x - .4 * h)), int(max(0, y - .3 * h)), int(min(im.width, x + w + .4 * h)), int(min(im.height, y + 1.2 * h))]; k = min(1, 320 / h); c = im.crop(b); c = c.resize((max(8, round(c.width * k)), max(8, round(c.height * k))), Image.LANCZOS); f = f"{n:04d}.jpg"; c.save(f"local/crops/{name}/" + f, quality=82)
        q = r["q"]; out.append(dict(file=f, src=name, group=f"{name}/" + r["clip"], who=f"{name}/{n}", box=[round((x - b[0]) * k, 1), round((y - b[1]) * k, 1), round(w * k, 1), round(h * k, 1)], h=round(h * k), label="".join(v[0] for v in q).replace("?", "U"), cover=[a for a, v in zip(("driver", "behind"), q) if v == "N*"]))
    return out
if __name__ == "__main__":
    K = {r["i"]: r for r in json.load(open(D + "practice_riders.json"))}; P = C.read("practice"); R = [dict(frame=K[i]["frame"], box=K[i]["box"], clip=K[i]["clip"], q=q) for i, q in answers("ans_teach.txt")]
    for k in (1, 2):
        L = {r["who"]: r for r in json.load(open(D + f"list{k}.json"))}; W = json.load(open(f"local/capr/cl{k}.json")); R += [dict(frame=L[W[i]]["file"], box=L[W[i]]["box"], clip=L[W[i]]["clip"], q=q) for i, q in answers(f"ans_cl{k}.txt")]
    taken = {p["clip"] for p in P}; A = [r for r in R if r["clip"] not in taken]; s = (looks(A) @ looks(P).T).max(1); print(len(R), "read,", len(R) - len(A), "in a practice picture; likeness", np.percentile(s, [50, 90, 97, 100]).round(3)); A = [r for r, v in zip(A, s) if v < SAME]
    out, lab = cut(A, "clear"), [dict(clip=r["clip"], box=r["box"], label="".join(r["q"])) for r in A]; json.dump(cut([p | dict(q=[p["driver"]] + ([p["behind"]] if p["behind"] != "-" else [])) for p in P], "clearp"), open("local/crops/clearp.json", "w"))
    json.dump(out, open("local/crops/clear.json", "w")); json.dump(lab, open("data/clear_teach.json", "w"), indent=0); H = [v for r in A for v in r["q"]]; print(len(A), "for teaching:", {v: H.count(v) for v in ("H", "N", "N*")})
