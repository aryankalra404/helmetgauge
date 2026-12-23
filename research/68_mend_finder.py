"""The training run left broken running averages in the finder's normalising layers, although its weights are fine. Work them out again from the training pictures.
usage: 68_mend_finder.py RUN   -> finder/runs/RUN/weights/mended.pt"""
import glob, random, sys
import cv2, numpy as np, torch
from ultralytics.data.augment import LetterBox
P = f"finder/runs/{sys.argv[1]}/weights/"; c = torch.load(P + "last.pt", map_location="cpu", weights_only=False); m = (c.get("ema") or c["model"]).float().cuda().eval(); B = [q for q in m.modules() if isinstance(q, torch.nn.BatchNorm2d)]
print("broken layers:", sum(bool((q.running_var <= 0).any() or not torch.isfinite(q.running_var).all() or not torch.isfinite(q.running_mean).all()) for q in B), "of", len(B), "lowest spread", min(float(q.running_var.min()) for q in B))
for q in B: q.reset_running_stats(); q.momentum = None; q.train()
F = sorted(glob.glob("finder/set/images/train/*")); random.Random(5).shuffle(F); box = LetterBox((640, 640), auto=False)
with torch.no_grad():
    for i in range(0, 3200, 32): m(torch.stack([torch.from_numpy(box(image=cv2.imread(f))[..., ::-1].copy()).permute(2, 0, 1) for f in F[i:i + 32]]).cuda().float() / 255)
for q in B: q.momentum = .03; q.eval()
c["ema"] = None; c["model"] = m.cpu().half(); torch.save(c, P + "mended.pt"); print("mended")
