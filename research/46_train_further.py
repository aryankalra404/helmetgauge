"""Teach the rider model further with the used-up pictures, starting from the model of round 3.
usage: 46_train_further.py NAME [--without Yangon,Naypyitaw,Pathein,round5] [--steps 600]   (what is named in --without is never shown to it)"""
import argparse, importlib, json, math, random, time
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from torch.utils.data import DataLoader, WeightedRandomSampler
T = importlib.import_module("27_train_rider_model")

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("name"); a.add_argument("--without", default=""); a.add_argument("--steps", type=int, default=600); a.add_argument("--lr", type=float, default=2e-5); a.add_argument("--bs", type=int, default=32); a.add_argument("--start", default="final"); a.add_argument("--hard", type=float, default=1, help="how much more often to show riders the round 3 model got wrong, mostly caps and hats"); o = a.parse_args()
    random.seed(1); np.random.seed(1); torch.manual_seed(1); dev = "mps" if torch.backends.mps.is_available() else "cpu"; out = [w for w in o.without.split(",") if w]
    A = [r | dict(src=s) for s in ("india", "india2", "myanmar", "myanmar2") for r in json.load(open(f"local/crops/{s}.json"))]
    A = [r for r in A if not any((r.get("part") or "") == w or r["group"].startswith(w) for w in out)]; n, V = {}, {}
    fix = {f"{f['clip']}/{f['track']}": f["now"] for f in json.load(open("data/myanmar_label_fixes.json"))} if o.hard != 1 else {}  # labels that are plainly wrong, seen by eye; None = leave out
    A = [r | dict(label=fix.get(r["who"], r["label"])) for r in A if fix.get(r["who"], "") is not None]; hard = {f"{h['clip']}/{h['track']}" for h in json.load(open("local/disagree/hard.json"))} if o.hard != 1 else set()
    for r in A: n[r["who"]] = n.get(r["who"], 0) + 1
    place = lambda r: "India" if r["src"].startswith("india") else r["group"].rsplit("_", 1)[0]
    for w in {(place(r), r["who"]) for r in A}: V[w[0]] = V.get(w[0], 0) + 1
    share = {p: v ** .5 for p, v in V.items() if p != "India"}; s = sum(share.values()); share = {p: .5 * v / s for p, v in share.items()} | dict(India=.5)  # half India; big places count for more, but not in full
    w = np.array([share[place(r)] / V[place(r)] / n[r["who"]] * (o.hard if r["who"] in hard else 1) for r in A]); print("shown more often:", len(hard & set(n))); print(len(A), "pictures of", len(n), "two-wheelers", V, flush=True)
    d = torch.load(f"local/rider/{o.start}.pt", weights_only=True); net = T.Net(d["base"]); net.load_state_dict({k: v.float() if v.is_floating_point() else v for k, v in d["state"].items()}); net.to(dev)
    ema = {k: v.detach().clone() for k, v in net.state_dict().items()}; L = net.body.config.num_hidden_layers; G = []
    for k, v in net.named_parameters():
        e = 0 if not k.startswith("body") else L + 1 if "embeddings" in k else L - int(k.split("layer.")[1].split(".")[0]) if "layer." in k else 0
        G.append(dict(params=[v], lr=(o.lr * .8 ** e) if k.startswith("body") else 1e-4, weight_decay=.05 if v.ndim > 1 else 0))
    opt = torch.optim.AdamW(G); top = [g["lr"] for g in G]; J = torch.tensor([1, 1, .5, 2, 2, .5, .5]).to(dev); t0, tot = time.time(), 0
    data = DataLoader(T.Riders(A, d["size"], True), o.bs, sampler=WeightedRandomSampler(torch.tensor(w), o.steps * o.bs, replacement=True), num_workers=5, drop_last=True, persistent_workers=True)
    for it, (x, y, k, _) in enumerate(data):
        f = min(1, (it + 1) / 50) * (.5 + .5 * math.cos(math.pi * it / o.steps)); net.train()
        for g, l in zip(G, top): g["lr"] = l * f
        x, y, k = x.to(dev), y.to(dev), k.to(dev); z = net(x)
        loss = (F.binary_cross_entropy_with_logits(z.float(), y * .97 + .015, reduction="none") * k * J).sum() / (k * J).sum(); opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); tot += loss.item() if it % 10 == 0 else 0
        with torch.no_grad():
            m = min(.995, (it + 1) / (it + 20)); st = net.state_dict(); q = [n for n in ema if ema[n].is_floating_point()]; torch._foreach_lerp_([ema[n] for n in q], [st[n] for n in q], 1 - m)
        if it % 50 == 49: print(f"{it + 1}/{o.steps} loss {tot / 5:.3f} {(time.time() - t0) / (it + 1) * 1000:.0f} ms a step", flush=True); tot = 0
    torch.save(dict(state={k: v.half().cpu() if v.is_floating_point() else v.cpu() for k, v in ema.items()}, base=d["base"], size=d["size"]), f"local/rider/{o.name}.pt"); print("minutes", round((time.time() - t0) / 60, 1))
