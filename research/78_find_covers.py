"""Look for caps, scarves and turbans among many riders with SigLIP 2, a general picture model. Our own models' answers are not used, so it is fair for a test too.
usage: 78_find_covers.py score LIST.json FOLDER OUT.npz        -> how much each head area looks like a cap, scarf or turban
       78_find_covers.py sheets LIST.json FOLDER OUT.npz NAME HOW_MANY [SKIP_LIST.json]   -> local/capr/NAME_N.jpg and NAME.json, best first, for reading by eye"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
GROUPS = dict(cover=["a person on a motorbike wearing a cap", "a person on a scooter wearing a baseball cap", "a man on a motorbike wearing a turban", "a woman on a scooter with a scarf over her head", "a woman on a motorbike with a dupatta covering her head", "a man with a cloth wrapped around his head riding a motorbike", "a woman wearing a hijab on a scooter", "a man wearing a skull cap on a motorbike", "a rider wearing a hat"],
              helmet=["a person on a motorbike wearing a helmet", "a rider wearing a black full face helmet", "a rider wearing a white helmet", "two people on a motorbike wearing helmets", "a person on a scooter wearing a half helmet"],
              hair=["a person on a motorbike with bare hair", "a man with black hair riding a motorbike without a helmet", "a woman with long hair on a scooter without a helmet", "a boy on a motorbike with no helmet"])
def top(im, box):
    x, y, w, h = box; a, b, c, d = max(0, x - .12 * w), max(0, y - .08 * h), min(im.width, x + 1.12 * w), min(im.height, y + .5 * h); return im.crop((int(a), int(b), int(c), int(d)))
def sheet(R, D, name, C=10, W=190, L=6):
    """Numbered head areas with no model answers."""
    for a in range(0, len(R), C * L):
        G = Image.new("RGB", (C * W, L * (W + 14)), "white"); d = ImageDraw.Draw(G)
        for j, r in enumerate(R[a:a + C * L]):
            im = Image.open(D + r["file"]).convert("RGB"); x, y, w, h = r["box"]; e = max(.58 * h, .95 * w); q = im.crop((int(x + w / 2 - e / 2), int(y - .08 * h), int(x + w / 2 + e / 2), int(y - .08 * h + e))).resize((W - 3, W - 3), Image.LANCZOS)
            X, Y = j % C * W, j // C * (W + 14); G.paste(q, (X, Y + 13)); d.text((X + 2, Y), str(a + j), fill="black", font_size=12)
        G.save(f"local/capr/{name}_{a // (C * L)}.jpg", quality=88)
    json.dump([r["who"] for r in R], open(f"local/capr/{name}.json", "w")); print(name, len(R))
if __name__ == "__main__":
    do, F, D, O = sys.argv[1:5]; R = [r for r in json.load(open(F)) if r["h"] >= 140]
    if do == "score":
        import torch
        from transformers import AutoModel, AutoProcessor
        dev = "cuda" if torch.cuda.is_available() else "mps"; N = "google/siglip2-base-patch16-224"; m = AutoModel.from_pretrained(N).to(dev).eval(); pr = AutoProcessor.from_pretrained(N); T = [t for g in GROUPS.values() for t in g]
        f = lambda v: v / v.norm(dim=-1, keepdim=True); out = lambda q: q if torch.is_tensor(q) else q.pooler_output
        with torch.no_grad():
            t = f(out(m.get_text_features(**pr(text=T, padding="max_length", max_length=64, truncation=True, return_tensors="pt").to(dev)))); E = []
            for a in range(0, len(R), 128): E.append(f(out(m.get_image_features(**pr(images=[top(Image.open(D + r["file"]).convert("RGB"), r["box"]) for r in R[a:a + 128]], return_tensors="pt").to(dev)))).float().cpu().numpy())
        E = np.concatenate(E); S = E @ t.float().cpu().numpy().T; i, G = 0, {}
        for g, q in GROUPS.items(): G[g] = S[:, i:i + len(q)]; i += len(q)
        z = lambda v: (v - v.mean(0)) / v.std(0); s = z(G["cover"]).max(1) - .5 * z(G["helmet"]).mean(1) - .25 * z(G["hair"]).mean(1); np.savez(O, score=s, emb=E.astype(np.float16)); print(len(R), "scored")
    else:
        name, n = sys.argv[5], int(sys.argv[6]); skip = set(json.load(open(sys.argv[7]))) if len(sys.argv) > 7 else set(); s = np.load(O)["score"]; I = [i for i in np.argsort(-s) if R[i]["who"] not in skip][:n]; sheet([R[i] for i in I], D, name)
