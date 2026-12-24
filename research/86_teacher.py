"""Round 10: a bigger general picture model (SigLIP 2 so400m, 384 px, Apache 2.0) as a teacher. It never runs in the app.
usage: 86_teacher.py feat NAME...   -> local/capr/big_NAME.npz: what the big model sees in every rider of local/crops/NAME.json, the whole rider and the head area
       (NAME "test9" = the used-up pictures of round 9)"""
import importlib, json, os, sys, time
import numpy as np
from PIL import Image
D = "local/capr/"; MODEL = "google/siglip2-so400m-patch14-384"
def rows(name):
    if name == "test9":
        S = importlib.import_module("81_cover_test"); L = json.load(open(S.LAB)); V = {r["who"]: r for r in json.load(open(D + "val.json"))} | {r["who"]: r for f in ("jodhpur_1112.json",) for r in json.load(open(D + f))}
        return [dict(who=r["who"], path=D + V[r["who"]]["file"], box=V[r["who"]]["box"]) for r in L]
    return [dict(who=r["who"] + "|" + r["file"], path=f"local/crops/{r['src']}/{r['file']}", box=r["box"]) for r in json.load(open(f"local/crops/{name}.json"))]
def cuts(r):
    """The whole rider and the head area, as squares."""
    im = Image.open(r["path"]).convert("RGB"); x, y, w, h = r["box"]; e = max(1.1 * h, 1.1 * w); a = im.crop((int(x + w / 2 - e / 2), int(y + h / 2 - e / 2), int(x + w / 2 + e / 2), int(y + h / 2 + e / 2))).resize((384, 384), Image.BICUBIC)
    e = max(.5 * h, .85 * w); return np.stack([np.asarray(a), np.asarray(im.crop((int(x + w / 2 - e / 2), int(y - .08 * h), int(x + w / 2 + e / 2), int(y - .08 * h + e))).resize((384, 384), Image.BICUBIC))])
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
