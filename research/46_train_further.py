"""Teach the rider model further with the used-up pictures, starting from the model of round 3.
With --base base it starts again from the bigger public model. --guesses adds the photos labelled by 49. It saves as it goes and carries on after a stop.
usage: 46_train_further.py NAME [--without Yangon,Naypyitaw,Pathein,round5] [--steps 600]   (what is named in --without is never shown to it)"""
import argparse, importlib, json, math, os, random, time, zlib
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from PIL import ImageFilter
from torch.utils.data import DataLoader, WeightedRandomSampler
T = importlib.import_module("27_train_rider_model")

W = importlib.import_module("55_night_and_rain"); plain = T.view

def kept_out(photo): return zlib.crc32(photo.encode()) % 4 == 0

def covers():
    """Heads read by eye by 80: who -> its line."""
    return {r["who"]: r for f in ("cover_labels2", "cover_labels") if os.path.exists(f"data/{f}.json") for r in json.load(open(f"data/{f}.json"))}
def doubted(M, low):
    """Round 10: a guess that the teacher (86) does not agree with, and that nobody read by eye, counts only this much."""
    A, n = json.load(open("local/capr/ans_big.json")), 0
    for i, m in enumerate(M):
        a = A.get(m["who"] + "|" + m["file"])
        if a: t = [low if (m["soft"][3 + q] >= .5) != (a[q] >= .5) else 1.0 for q in (0, 1)]; M[i] = m | dict(trust=t); n += t[0] < 1
    print("guesses the teacher doubts:", n, flush=True); return M
def fresh():
    """Round 10: riders of new Bengaluru photos (85, training part) read by eye."""
    C = {r["who"]: r for r in json.load(open("data/cover_labels2.json"))}; return [r | dict(group="n/" + r["group"], label=C[r["who"]]["driver"].replace("?", "U") + C[r["who"]]["behind"], cover=C[r["who"]]["cover"]) for r in json.load(open("local/crops/new.json")) if r["who"] in C and r["side"] == "train"]
def clear():
    """Sharp daytime pictures from Gujarat and Chennai (93), read by eye. The practice riders of 93 and other riders in the same pictures are not in here."""
    return json.load(open("local/crops/clear.json"))
def used_up():
    """The pictures of round 9, which may be learned from once that test is over."""
    V = {r["who"]: r for f in ("val", "jodhpur_1112") for r in json.load(open(f"local/capr/{f}.json"))}
    return [dict(file=V[r["who"]]["file"], src="../capr", group="t9/" + r["who"], who=r["who"], box=V[r["who"]]["box"], label=r["driver"].replace("?", "U") + r["behind"], cover=r["cover"]) for r in {q["who"]: q for q in json.load(open("data/test9_labels.json"))}.values() if r["driver"] + r["behind"] != "??"]
def corrected(m, c):
    """A guessed picture with the heads read by eye put right."""
    s = list(m["soft"]); s[0] = .97
    for at, l in ((0, c["driver"]), (1, c["behind"])):
        if l != "?": s[3 + at], s[5 + at] = float(l == "N"), 1.0
    if c["behind"] != "?": s[1] = .97
    return m | dict(soft=s)

class Riders(T.Riders):
    """As before, and pictures with guessed answers: chances instead of yes or no. A question that does not apply (who sits behind, when nobody does) counts less.
    A share of them (weather) is turned into dusk, night or rain on the way."""
    weather = headblur = 0; low = .74
    def seen(s, im, box, size):
        if random.random() < s.headblur:  # the Bengaluru photos have blurred faces; blur any head now and then, helmet or not, so that blur itself says nothing
            x, y, w, h = box; k = random.uniform(.2, .3); B = tuple(int(v) for v in (x + w * random.uniform(0, .2), y + .03 * h, x + w * random.uniform(.8, 1), y + k * h)); B = max(B[0], 0), max(B[1], 0), min(B[2], im.width), min(B[3], im.height)
            if B[2] - B[0] > 4 and B[3] - B[1] > 4: im = im.copy(); im.paste(im.crop(B).filter(ImageFilter.GaussianBlur(max(1, random.uniform(.01, .03) * h))), B[:2])
        c = plain(im, box, size, s.low)
        if random.random() >= s.weather: return c
        return W.night(c, random.random() ** 1.3) if random.random() < .65 else W.rain(c, random.random())
    def __getitem__(s, i):
        T.view = s.seen; q = s.R[i]
        if "soft" not in q: return super().__getitem__(i)
        s.R[i] = q | dict(label="-"); x, *_ = super().__getitem__(i); s.R[i] = q; r, two, more, nd, nb, rd, rb = q["soft"]
        return x, torch.tensor(q["soft"], dtype=torch.float32), torch.tensor([1, r, r * two, r * rd * q.get("trust", (1, 1))[0], r * two * rb * q.get("trust", (1, 1))[1], r, r * two], dtype=torch.float32), i

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("name"); a.add_argument("--without", default=""); a.add_argument("--steps", type=int, default=600); a.add_argument("--lr", type=float, default=2e-5); a.add_argument("--bs", type=int, default=32); a.add_argument("--start", default="final"); a.add_argument("--hard", type=float, default=1, help="how much more often to show riders the round 3 model got wrong, mostly caps and hats"); a.add_argument("--base", default=""); a.add_argument("--size", type=int, default=280); a.add_argument("--guesses", type=float, default=0, help="share of the pictures that come from guessed photos"); a.add_argument("--caps", type=float, default=15, help="how much more often to show the guessed photos that were corrected by eye"); a.add_argument("--rain", type=float, default=0); a.add_argument("--clips", type=float, default=0); a.add_argument("--all", action="store_true", help="also learn from the police photos kept for practice, for the final model"); a.add_argument("--fold", type=int, default=-1, help="keep this half of the clips (0 or 1) out, to see if they help"); a.add_argument("--police", type=float, default=0, help="share of the pictures that come from police cameras"); a.add_argument("--nots", type=float, default=.08, help="share of the pictures that show no motorbike rider: cycles, walkers, carts"); a.add_argument("--weather", type=float, default=0, help="share of the pictures turned into dusk, night or rain"); a.add_argument("--also", default="", help="more guessed photos, e.g. more3"); a.add_argument("--night", type=float, default=5, help="how much more often to show real night photos than other guessed ones"); a.add_argument("--covers", type=float, default=0, help="how much more often to show heads in caps, scarves and turbans read by eye (80), drivers and passengers"); a.add_argument("--clear", type=float, default=0); a.add_argument("--headblur", type=float, default=0); a.add_argument("--fresh", type=float, default=0); a.add_argument("--doubt", type=float, default=1); a.add_argument("--jodhpur", type=float, default=0, help="share of the pictures from the dry Jodhpur drive, read by eye (84)"); a.add_argument("--hold-covers", action="store_true", help="keep a quarter of those out, to choose with (82)"); a.add_argument("--workers", type=int, default=5); a.add_argument("--bigger", type=int, default=0, help="go on with bigger pictures, in pixels"); a.add_argument("--low", type=float, default=.74, help="how far down the two-wheeler the picture goes; .36 = a closer look at the heads"); a.add_argument("--stop-after", type=int, default=0); o = a.parse_args()
    random.seed(1); np.random.seed(1); torch.manual_seed(1); dev = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"; out = [w for w in o.without.split(",") if w]
    A = [r | dict(src=s) for s in ("india", "india2", "myanmar", "myanmar2") for r in json.load(open(f"local/crops/{s}.json"))]
    A = [r for r in A if not any((r.get("part") or "") == w or r["group"].startswith(w) for w in out)]; n, V = {}, {}
    fix = {f"{f['clip']}/{f['track']}": f["now"] for f in json.load(open("data/myanmar_label_fixes.json"))} if o.hard != 1 else {}  # labels that are plainly wrong, seen by eye; None = leave out
    A = [r | dict(label=fix.get(r["who"], r["label"])) for r in A if fix.get(r["who"], "") is not None]; hard = {f"{h['clip']}/{h['track']}" for h in json.load(open("local/disagree/hard.json"))} if o.hard != 1 else set()
    for r in A: n[r["who"]] = n.get(r["who"], 0) + 1
    place = lambda r: "India" if r["src"].startswith("india") else r["group"].rsplit("_", 1)[0]
    for w in {(place(r), r["who"]) for r in A}: V[w[0]] = V.get(w[0], 0) + 1
    share = {p: v ** .5 for p, v in V.items() if p != "India"}; s = sum(share.values()); share = {p: .5 * v / s for p, v in share.items()} | dict(India=.5)  # half India; big places count for more, but not in full
    w = np.array([share[place(r)] / V[place(r)] / n[r["who"]] * (o.hard if r["who"] in hard else 1) for r in A]); print("shown more often:", len(hard & set(n))); print(len(A), "pictures of", len(n), "two-wheelers", V, flush=True)
    if o.guesses:
        M = [m for f in ["more"] + [f for f in o.also.split(",") if f] for m in json.load(open(f"local/crops/{f}.json"))]; eye = {r["who"]: r["driver"] for r in json.load(open("data/cap_labels.json"))}  # caps, prayer caps, turbans and look-alike helmets, read by eye
        fixed = json.load(open("data/night_fixes.json"))  # night guesses put right by eye
        M = [m | (dict(label=fixed[m["who"]], soft=T.target(fixed[m["who"]])[0].tolist()) if m["who"] in fixed else {}) for m in M]
        M = [m | dict(soft=m["soft"][:3] + [float(eye[m["who"]] == "N")] + m["soft"][4:5] + [1.0] + m["soft"][6:]) if m["who"] in eye else m for m in M]; g = np.array([o.caps if m["who"] in eye else 3 * o.night if m["who"] in fixed else o.night if m["src"] == "night" else 1.0 for m in M])
        if o.covers:
            C = covers(); keep = [i for i, m in enumerate(M) if not (o.hold_covers and m["who"] in C and kept_out(m["group"]))]; M, g = [M[i] for i in keep], g[keep]; g = np.array([(o.covers if C[m["who"]]["cover"] else o.covers / 2) if m["who"] in C else v for m, v in zip(M, g)]); M = [corrected(m, C[m["who"]]) if m["who"] in C else m for m in M]; print("and", sum(m["who"] in C for m in M), "with caps, scarves, turbans and look-alikes read by eye, drivers and passengers", flush=True)
        if o.doubt < 1: eyes = set(covers()) | set(eye) | set(fixed); R = [m for m in M if m["who"] not in eyes]; g = np.concatenate([g[[m["who"] in eyes for m in M]], g[[m["who"] not in eyes for m in M]]]); M = [m for m in M if m["who"] in eyes] + doubted(R, o.doubt)
        w = np.concatenate([w / w.sum() * (1 - o.guesses), g / g.sum() * o.guesses]); A += M; print("and", len(M), "guessed,", len(eye), "of them corrected by eye", flush=True)
    if o.nots and os.path.exists("local/crops/not.json"):  # cycles, walkers and carts. A quarter of the photos is kept out, to see if it learned
        M = [r for r in json.load(open("local/crops/not.json")) if not kept_out(r["group"])]; g = np.array([1.0 if "_cycle" in r["file"] else 5.0 for r in M])  # walkers and carts are rarer here than cycles
        w = np.concatenate([w / w.sum() * (1 - o.nots), g / g.sum() * o.nots]); A += M; print("and", len(M), "that are not riders", flush=True)
    if o.police:  # real police cameras, labelled by their makers. A quarter of camera A and two roads of cut-outs are kept out for practice (see 69)
        kept = importlib.import_module("69_police_cameras").for_practice; M = [r for r in json.load(open("local/crops/police.json")) if o.all or not kept(r["group"][7:])]; g = np.array([2.0 if "N" in r["label"] else 1.0 for r in M])
        w = np.concatenate([w / w.sum() * (1 - o.police), g / g.sum() * o.police]); A += M; print("and", len(M), "from police cameras,", sum("N" in r["label"] for r in M), "with a bare head", flush=True)
    if o.rain:  # one real rain drive in Jodhpur, minutes 0 to 4:30, read by eye (71)
        M = json.load(open("local/crops/rainy.json")); g = np.array([.4 if r["label"] == "-" else 2.0 if set(r["label"]) & set("HN") else .7 for r in M]); w = np.concatenate([w / w.sum() * (1 - o.rain), g / g.sum() * o.rain]); A += M; print("and", len(M), "from the rain drive", flush=True)
    if o.clips:  # night, rain and village clips set aside for training, read by eye (65)
        M = [r for r in json.load(open("local/crops/clips.json")) if o.fold < 0 or zlib.crc32(r["group"].encode()) % 2 != o.fold]; g = np.array([.4 if r["label"] == "-" else 2.0 if "N" in r["label"] else 1.0 for r in M]); w = np.concatenate([w / w.sum() * (1 - o.clips), g / g.sum() * o.clips]); A += M; print("and", len(M), "from weather clips", flush=True)
    if o.jodhpur:
        M = [r for r in json.load(open("local/crops/capj.json")) if not (o.hold_covers and kept_out(r["group"]))]; g = np.array([2.0 if r["cover"] else 1.0 for r in M]); w = np.concatenate([w / w.sum() * (1 - o.jodhpur), g / g.sum() * o.jodhpur]); A += M; print("and", len(M), "from the dry Jodhpur drive,", sum(len(r["cover"]) for r in M), "covered heads", flush=True)
    if o.clear:
        M = clear(); g = np.array([2.5 if r["cover"] else 1.0 for r in M]); w = np.concatenate([w / w.sum() * (1 - o.clear), g / g.sum() * o.clear]); A += M; print("and", len(M), "sharp daytime ones,", sum(len(r["cover"]) for r in M), "covered heads", flush=True)
    if o.fresh:
        M = [r for r in fresh() if not (o.hold_covers and kept_out(r["group"]))] + ([] if o.hold_covers else used_up()); g = np.array([2.0 if r["cover"] else 1.0 for r in M]); w = np.concatenate([w / w.sum() * (1 - o.fresh), g / g.sum() * o.fresh]); A += M; print("and", len(M), "read by eye in round 10,", sum(len(r["cover"]) for r in M), "covered heads", flush=True)
    d = dict(base=o.base, size=o.size) if o.base else torch.load(f"local/rider/{o.start}.pt", weights_only=True); net = T.Net(d["base"])
    d["size"] = o.bigger or d["size"]; Riders.low = o.low
    if not o.base: net.load_state_dict({k: v.float() if v.is_floating_point() else v for k, v in d["state"].items()})
    net.to(dev)
    ema = {k: v.detach().clone() for k, v in net.state_dict().items()}; L = net.body.config.num_hidden_layers; G = []
    for k, v in net.named_parameters():
        e = 0 if not k.startswith("body") else L + 1 if "embeddings" in k else L - int(k.split("layer.")[1].split(".")[0]) if "layer." in k else 0
        G.append(dict(params=[v], lr=(o.lr * .8 ** e) if k.startswith("body") else (5e-4 if o.base else 1e-4), weight_decay=.05 if v.ndim > 1 else 0))
    opt = torch.optim.AdamW(G); top = [g["lr"] for g in G]; J = torch.tensor([1, 1, .5, 2, 2, .5, .5]).to(dev); t0, tot = time.time(), 0
    P, first = f"local/rider/{o.name}.part", 0
    if os.path.exists(P):
        q = torch.load(P, weights_only=True); net.load_state_dict(q["net"]); opt.load_state_dict(q["opt"]); ema = {k: v.to(dev) for k, v in q["ema"].items()}; first = q["at"]; print("carrying on at", first, flush=True)
    S = Riders(A, d["size"], True); S.weather, S.headblur = o.weather, o.headblur
    data = DataLoader(S, o.bs, sampler=WeightedRandomSampler(torch.tensor(w), (o.steps - first) * o.bs, replacement=True, generator=torch.Generator().manual_seed(first + 1)), num_workers=o.workers, drop_last=True, persistent_workers=True)
    for it, (x, y, k, _) in enumerate(data, first):
        f = min(1, (it + 1) / 50) * (.5 + .5 * math.cos(math.pi * it / o.steps)); net.train()
        for g, l in zip(G, top): g["lr"] = l * f
        x, y, k = x.to(dev), y.to(dev), k.to(dev)
        with torch.autocast(dev, torch.bfloat16, enabled=dev == "cuda"): z = net(x)
        loss = (F.binary_cross_entropy_with_logits(z.float(), y * .97 + .015, reduction="none") * k * J).sum() / (k * J).sum(); opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); tot += loss.item() if it % 10 == 0 else 0
        with torch.no_grad():
            m = min(.995, (it + 1) / (it + 20)); st = net.state_dict(); q = [n for n in ema if ema[n].is_floating_point()]; torch._foreach_lerp_([ema[n] for n in q], [st[n] for n in q], 1 - m)
        if it % 50 == 49: print(f"{it + 1}/{o.steps} loss {tot / 5:.3f} {(time.time() - t0) / (it + 1 - first) * 1000:.0f} ms a step", flush=True); tot = 0
        if it % 250 == 249: torch.save(dict(net=net.state_dict(), opt=opt.state_dict(), ema=ema, at=it + 1), P + "w"); os.replace(P + "w", P)
        if o.stop_after and it + 1 - first >= o.stop_after: print("stopped to test"); raise SystemExit
    torch.save(dict(state={k: v.half().cpu() if v.is_floating_point() else v.cpu() for k, v in ema.items()}, base=d["base"], size=d["size"], low=o.low), f"local/rider/{o.name}.pt"); print("minutes", round((time.time() - t0) / 60, 1))
    if os.path.exists(P): os.remove(P)
