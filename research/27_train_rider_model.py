"""One model that looks at a whole two-wheeler once and answers everything: ridden? second rider? third? helmet on each? can it be read?
Small DINOv2 (Apache 2.0) trained further on both countries. Runs on a graphics card or on a Mac.
usage: 27_train_rider_model.py NAME [--without TOWN] [--epochs N] [--size 280] [--base small|base] [--final]
Without --final, the Indian "check" pictures (used-up round 2 test) and the town given in --without are kept out and scored."""
import argparse, json, math, os, random, time
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from PIL import Image, ImageFilter
from sklearn.metrics import roc_auc_score
from torch.utils.data import DataLoader, Dataset
OUTS = ("ridden", "two", "more", "no_driver", "no_behind", "read_driver", "read_behind"); GREY = (124, 116, 104)

def target(l):
    """Answers and which of them are known."""
    y, k = np.zeros(7, np.float32), np.zeros(7, np.float32); part = l.endswith("?"); l = l.rstrip("?"); k[0] = 1
    if l == "-": return y, k
    y[0] = 1; n = len(l)
    if not part:
        y[1], k[1] = n > 1, 1
        if n > 1: y[2], k[2] = n > 2, 1
    for a, who in ((0, l[:1]), (1, l[1:])):
        clear = [c for c in who if c != "U"]
        if who and not (a and part): y[5 + a], k[5 + a] = bool(clear), 1
        if clear: y[3 + a], k[3 + a] = clear.count("N") / len(clear), 1
    return y, k

def view(im, box, size, r=None):
    """The upper three quarters of the two-wheeler, on a square. r: random changes for training."""
    x, y, w, h = box
    if r: s = 1 + r.uniform(-.08, .08); x, y, w, h = x + r.uniform(-.06, .06) * w, y + r.uniform(-.05, .05) * h, w * s, h * (s + r.uniform(-.04, .04))
    X = (x - .08 * w, y - .14 * h, x + 1.08 * w, y + .74 * h); s = size / max(X[2] - X[0], X[3] - X[1]); cx, cy = (X[0] + X[2]) / 2, (X[1] + X[3]) / 2; q = size / 2 / s
    c = im.transform((size, size), Image.AFFINE, (1 / s, 0, cx - q, 0, 1 / s, cy - q), Image.BICUBIC, fillcolor=GREY) if s > .8 else im.crop(tuple(int(t) for t in (cx - q, cy - q, cx + q, cy + q))).resize((size, size), Image.BILINEAR)
    m = Image.new("L", (size, size), 0); a, b = int((X[0] - cx + q) * s), int((X[1] - cy + q) * s); m.paste(255, (max(0, a), max(0, b), size - max(0, a), size - max(0, b))); return Image.composite(c, Image.new("RGB", c.size, GREY), m)

class Riders(Dataset):
    def __init__(s, R, size, train): s.R, s.size, s.train = R, size, train
    def __len__(s): return len(s.R)
    def __getitem__(s, i):
        q = s.R[i]; im = Image.open(f"local/crops/{q['src']}/{q['file']}").convert("RGB"); r = random if s.train else None
        if r and r.random() < .3:  # seen from further away
            k = r.uniform(.3, .8); b = im.size; im = im.resize((max(8, int(b[0] * k)), max(8, int(b[1] * k))), Image.BILINEAR).resize(b, Image.BILINEAR)
        c = view(im, q["box"], s.size, r)
        if r:
            if r.random() < .5: c = c.transpose(Image.FLIP_LEFT_RIGHT)
            if r.random() < .15: c = c.filter(ImageFilter.GaussianBlur(r.uniform(.5, 2)))
        x = torch.from_numpy(np.asarray(c, np.float32).transpose(2, 0, 1) / 255)
        if r:
            x = ((x - .5) * r.uniform(.6, 1.3) + .5 + r.uniform(-.2, .15)).clamp(0, 1) ** r.uniform(.7, 1.5); g = x.mean(0, keepdim=True); x = (g + (x - g) * r.uniform(.3, 1.3)).clamp(0, 1)
            x = (x * torch.tensor([r.uniform(.9, 1.1) for _ in range(3)])[:, None, None]).clamp(0, 1)
        y, k = target(q["label"]); return x, torch.from_numpy(y), torch.from_numpy(k), i

class Net(nn.Module):
    def __init__(s, base="small"):
        super().__init__(); from transformers import AutoModel
        s.body = AutoModel.from_pretrained(f"facebook/dinov2-{base}"); d = s.body.config.hidden_size; s.look = nn.Parameter(torch.randn(len(OUTS), d) * .02); s.at = nn.MultiheadAttention(d, 6, batch_first=True); s.norm = nn.LayerNorm(d); s.out = nn.Parameter(torch.zeros(len(OUTS), d)); s.bias = nn.Parameter(torch.zeros(len(OUTS)))
        s.register_buffer("mu", torch.tensor([.485, .456, .406])[:, None, None]); s.register_buffer("sd", torch.tensor([.229, .224, .225])[:, None, None])
    def forward(s, x):
        h = s.body((x - s.mu) / s.sd, interpolate_pos_encoding=True).last_hidden_state; q = s.look[None].expand(len(x), -1, -1)
        z = s.norm(q + s.at(q, h, h, need_weights=False)[0]); return (z * s.out).sum(-1) + s.bias  # each question looks where it needs to

def run(net, R, size, dev, bs=64):
    P = np.zeros((len(R), 7)); net.eval()
    with torch.no_grad():
        for x, _, _, i in DataLoader(Riders(R, size, False), bs, num_workers=4): P[i] = (net(x.to(dev)).float().sigmoid().cpu().numpy())
    return P

def report(name, R, P):
    """Chances are averaged over the pictures of one two-wheeler first."""
    W = {}
    for r, p in zip(R, P): W.setdefault(r["who"], [r["label"], []])[1].append(np.log(p.clip(1e-4, 1 - 1e-4) / (1 - p.clip(1e-4, 1 - 1e-4))))
    Y = [target(l) for l, _ in W.values()]; y, k = np.array([a for a, _ in Y]), np.array([b for _, b in Y]); p = 1 / (1 + np.exp(-np.array([np.mean(z, 0) for _, z in W.values()]))); out = {}
    for j, o in enumerate(OUTS):
        m = (k[:, j] > 0) & ((y[:, j] == 0) | (y[:, j] == 1)); a, b = y[m, j], p[m, j]
        if len(set(a)) > 1: ll = -np.mean(np.log(np.where(a > 0, b, 1 - b).clip(1e-4))); t = max(np.linspace(.02, .98, 97), key=lambda t: (b[a > 0] > t).mean() + (b[a == 0] <= t).mean()); out[o] = dict(auc=roc_auc_score(a, b), best=((b[a > 0] > t).mean() + (b[a == 0] <= t).mean()) / 2, share=a.mean(), says=b.mean(), loss=ll, n=len(a))
    print(name, " | ".join(f"{o} AUC {q['auc']:.3f} bal {q['best']:.3f} true {q['share']:.2f} says {q['says']:.2f} n{q['n']}" for o, q in out.items()), flush=True); return out

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("name"); a.add_argument("--without", default="NyaungU"); a.add_argument("--epochs", type=float, default=4); a.add_argument("--size", type=int, default=280); a.add_argument("--base", default="small"); a.add_argument("--final", action="store_true"); a.add_argument("--lr", type=float, default=3e-5); a.add_argument("--bs", type=int, default=32); a.add_argument("--only", default=""); a.add_argument("--workers", type=int, default=6); a.add_argument("--minutes", type=float, default=1e9); o = a.parse_args()
    dev = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"; random.seed(0); np.random.seed(0); torch.manual_seed(0)
    A = [r | dict(src=s) for s in ("india", "myanmar") for r in json.load(open(f"local/crops/{s}.json"))]; keep_out = lambda r: not o.final and (r.get("part") == "check" or r["src"] == "myanmar" and r["group"].startswith(o.without))
    Tr, Ch = [r for r in A if not keep_out(r) and (not o.only or r["src"] == o.only)], [r for r in A if keep_out(r)]; n = {}
    for r in Tr: n[r["who"]] = n.get(r["who"], 0) + 1
    S = {s: sum(r["src"] == s for r in Tr) for s in ("india", "myanmar")}; share = dict(india=.5, myanmar=.5) if all(S.values()) else dict(india=1, myanmar=1); w = np.array([share[r["src"]] / n[r["who"]] for r in Tr])
    for s in S: q = np.array([r["src"] == s for r in Tr]); w[q] *= share[s] / max(w[q].sum(), 1e-9) if q.any() else 1
    per = min(len(Tr), 2 * len({r["who"] for r in Tr})); steps = int(per * o.epochs / o.bs); print("training pictures", S, "checked on", len(Ch), "| steps", steps, "on", dev, flush=True)
    net = Net(o.base).to(dev); ema = {k: v.detach().clone() for k, v in net.state_dict().items()}; L = net.body.config.num_hidden_layers; G = []
    for k, v in net.named_parameters():
        d = 0 if not k.startswith("body") else L + 1 if "embeddings" in k else L - int(k.split("layer.")[1].split(".")[0]) if "layer." in k else 0
        G.append(dict(params=[v], lr=(o.lr * .8 ** d) if k.startswith("body") else 5e-4, weight_decay=.05 if v.ndim > 1 else 0))
    opt = torch.optim.AdamW(G); top = [g["lr"] for g in G]; pick = torch.utils.data.WeightedRandomSampler(torch.tensor(w), steps * o.bs, replacement=True); t0 = time.time(); tot = 0; J = torch.tensor([1, 1, .5, 2, 2, .5, .5]).to(dev)
    amp = torch.autocast(dev, torch.bfloat16 if dev == "cuda" else torch.float16, enabled=dev == "cuda")
    for it, (x, y, k, _) in enumerate(DataLoader(Riders(Tr, o.size, True), o.bs, sampler=pick, num_workers=o.workers, drop_last=True, persistent_workers=True)):
        f = min(1, (it + 1) / 100) * (.5 + .5 * math.cos(math.pi * it / steps)); net.train()
        for g, l in zip(G, top): g["lr"] = l * f
        x, y, k = x.to(dev), y.to(dev), k.to(dev)
        with amp: z = net(x)
        loss = (F.binary_cross_entropy_with_logits(z.float(), y * .97 + .015, reduction="none") * k * J).sum() / (k * J).sum(); opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); tot += loss.item() if it % 10 == 0 else 0
        with torch.no_grad():
            m = min(.998, (it + 1) / (it + 20)); st = net.state_dict(); q = [n for n in ema if ema[n].is_floating_point()]; torch._foreach_lerp_([ema[n] for n in q], [st[n] for n in q], 1 - m)
        if it % 100 == 99: print(f"{it + 1}/{steps} loss {tot / 10:.3f} {(time.time() - t0) / (it + 1) * 1000:.0f} ms a step", flush=True); tot = 0
        if time.time() - t0 > o.minutes * 60: print("out of time at", it); break
    net.load_state_dict(ema); os.makedirs("local/rider", exist_ok=True); torch.save(dict(state={k: v.half().cpu() if v.is_floating_point() else v.cpu() for k, v in ema.items()}, base=o.base, size=o.size), f"local/rider/{o.name}.pt"); res = {}
    for nm in ("india", "myanmar"):
        R = [r for r in Ch if r["src"] == nm]
        if R: P = run(net, R, o.size, dev); res[nm] = report(nm, R, P); np.savez(f"local/rider/{o.name}_{nm}.npz", P=P, who=[r["who"] for r in R])
    json.dump(res, open(f"local/rider/{o.name}.json", "w"), indent=1, default=float); print("minutes", round((time.time() - t0) / 60, 1))
