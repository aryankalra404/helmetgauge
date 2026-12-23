"""Camera frame in, list of two-wheelers with their riders out.

Steps: find two-wheelers -> find people on each one -> cut out heads -> describe each head with two image models
-> small classifiers decide "wearing", "not wearing" or "cannot tell" -> decide who is driving.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

MIN_HEIGHT = 150  # two-wheelers smaller than this (pixels) are too far away to read
TWO_WHEELER_URL = "https://huggingface.co/iisc-aim/UVH-26/resolve/main/weights/YOLOv11-S/UVH-26-MV-YOLOv11-S.pt"
MODEL_DIR = Path(os.environ.get("HELMETGAUGE_MODELS", Path.home() / ".cache" / "helmetgauge"))


@dataclass
class Person:
    head: tuple[float, float, float]  # centre x, centre y, size, in frame pixels
    body: tuple[float, float, float, float]
    conf: float
    pose: list  # 17 x (x, y, confidence), in frame pixels
    role: str = "driver"
    p_no: float | None = None  # chance of no helmet
    p_read: float | None = None  # chance the head can be read at all


@dataclass
class Vehicle:
    box: tuple[float, float, float, float]  # x, y, width, height
    conf: float
    people: list[Person] = field(default_factory=list)


def device() -> str:
    import torch

    return "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"


def _weights(name: str, url: str | None = None) -> str:
    for d in (MODEL_DIR, Path("local/models")):
        if (d / name).exists():
            return str(d / name)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    if url:
        import urllib.request

        print(f"Downloading {name} (first run only)...", flush=True)
        tmp = MODEL_DIR / (name + ".part")
        urllib.request.urlretrieve(url, tmp)
        tmp.rename(MODEL_DIR / name)
    return str(MODEL_DIR / name)  # Ultralytics fetches its own file when it is missing


def _iou(a, b) -> float:
    x = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    y = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    return x * y / (a[2] * a[3] + b[2] * b[3] - x * y + 1e-9)


def order_people(people: list[Person]) -> list[int]:
    """Driver first. The driver is the person furthest forward along the way the bike faces."""
    if len(people) < 2:
        return list(range(len(people)))
    k = np.array([p.pose for p in people], float)
    size = np.mean([p.head[2] for p in people])
    front, side = [], []
    for q in k:
        if min(q[5, 2], q[6, 2]) > 0.3:
            front.append((q[5, 0] - q[6, 0]) / size)  # left shoulder on the right of the picture = facing us
        for a, b in ((9, 5), (10, 6), (13, 11), (14, 12)):  # wrists ahead of shoulders, knees ahead of hips
            if min(q[a, 2], q[b, 2]) > 0.3:
                side.append((q[a, 0] - q[b, 0]) / size)
    f = np.clip(np.mean(front), -1, 1) if front else 0.0
    s = np.clip(np.mean(side), -1, 1) if side else 0.0
    h = np.array([p.head[:2] for p in people]) / size
    ahead = h[:, 0] * s + h[:, 1] * f  # facing us: the driver's head is lower in the picture
    return [int(i) for i in np.argsort(-ahead, kind="stable")]


class Finder:
    """Finds two-wheelers and the people on them. No helmet decision yet."""

    def __init__(self):
        from ultralytics import YOLO

        self.dev = device()
        self.bikes = YOLO(_weights("UVH-26-MV-YOLOv11-S.pt", TWO_WHEELER_URL))
        self.pose = YOLO(_weights("yolo11m-pose.pt"))
        self.bike_class = [k for k, v in self.bikes.names.items() if v == "Two-wheeler"]

    def vehicles(self, im: Image.Image, conf=0.3) -> list[Vehicle]:
        r = self.bikes.predict(im, imgsz=1280, conf=conf, classes=self.bike_class, device=self.dev, verbose=False)[0]
        out: list[Vehicle] = []
        for (x1, y1, x2, y2), c in zip(r.boxes.xyxy.cpu().numpy(), r.boxes.conf.cpu().numpy()):
            b = (float(x1), float(y1), float(x2 - x1), float(y2 - y1))
            if b[3] >= MIN_HEIGHT and all(_iou(b, v.box) < 0.6 for v in out):
                out.append(Vehicle(b, float(c)))
        return out

    def people(self, im: Image.Image, vehicles: list[Vehicle]) -> None:
        if not vehicles:
            return
        crops, origin = [], []
        for v in vehicles:
            x, y, w, h = v.box
            X = (int(max(0, x - .08 * w)), int(max(0, y - .1 * h)),
                 int(min(im.width, x + 1.08 * w)), int(min(im.height, y + 1.04 * h)))
            c = im.crop(X)
            s = 640 / max(c.size)
            crops.append(c.resize((max(1, int(c.width * s)), max(1, int(c.height * s))), Image.BICUBIC))
            origin.append((X[0], X[1], s))
        res = []
        for j in range(0, len(crops), 16):
            res += self.pose.predict(crops[j:j + 16], imgsz=640, conf=.05, iou=.6, device=self.dev, verbose=False)
        for v, r, c, (ox, oy, s) in zip(vehicles, res, crops, origin):
            W, H = c.size
            found = []
            for b, cf, k, kc in zip(r.boxes.xyxy.cpu().numpy(), r.boxes.conf.cpu().numpy(),
                                    r.keypoints.xy.cpu().numpy(), r.keypoints.conf.cpu().numpy()):
                x1, y1, x2, y2 = b
                w, h = x2 - x1, y2 - y1
                if h < .2 * H or x2 < .2 * W or x1 > .8 * W or y2 < .3 * H or y1 > .5 * H:
                    continue
                face, sh = kc[:5] > .3, kc[5:7] > .3
                hs = max(.30 * h if not sh.all() else 1.25 * abs(k[5, 0] - k[6, 0]), .26 * h)
                hs = min(hs, .42 * h, W)
                cx = k[:5][face][:, 0].mean() if face.any() else k[5:7][sh][:, 0].mean() if sh.any() else (x1 + x2) / 2
                area = float(w * h * (1 - abs((x1 + x2) / 2 / W - .5)))
                P = Person((ox + cx / s, oy + (y1 + .42 * hs) / s, hs / s),
                           (ox + x1 / s, oy + y1 / s, w / s, h / s), float(cf),
                           [[ox + a / s, oy + b_ / s, float(q)] for (a, b_), q in zip(k, kc)])
                found.append((area, P))
            sure = [f for f in found if f[1].conf >= .2]
            found = sorted(sure or found, key=lambda t: -t[0])
            v.people = [p for a, p in found if a >= .35 * found[0][0]][:3]
        self._one_vehicle_each(vehicles)
        for v in vehicles:
            order = order_people(v.people)
            v.people = [v.people[i] for i in order]
            for j, p in enumerate(v.people):
                p.role = "passenger" if j else "driver"

    @staticmethod
    def _one_vehicle_each(vehicles: list[Vehicle]) -> None:
        """The same person can show up in two overlapping crops. Keep them on the vehicle they sit over best."""
        def fit(v, p):
            x, y, w, h = v.box
            bx, by, bw, bh = p.body
            return abs(bx + bw / 2 - x - w / 2) / w + abs(by - y) / h

        flat = sorted(((fit(v, p), i, p) for i, v in enumerate(vehicles) for p in v.people), key=lambda t: t[0])
        kept: list[tuple[int, Person]] = []
        for _, i, p in flat:
            if all(np.hypot(p.head[0] - q.head[0], p.head[1] - q.head[1]) > .5 * max(p.head[2], q.head[2])
                   for _, q in kept):
                kept.append((i, p))
        for i, v in enumerate(vehicles):
            v.people = [p for p in v.people if any(p is q for _, q in kept)]


def head_crops(im: Image.Image, p: Person) -> tuple[Image.Image, Image.Image]:
    cx, cy, s = p.head
    return tuple(im.crop((int(cx - q * s), int(cy - q * s), int(cx + q * s), int(cy + q * s)))
                 .resize((224, 224), Image.BICUBIC) for q in (.5, .85))


class Describer:
    """Turns head pictures into numbers with DINOv2 (wide crop) and CLIP (tight crop)."""

    MODELS = (("dino", "facebook/dinov2-base", 1), ("clip", "openai/clip-vit-base-patch16", 0))

    def __init__(self):
        from transformers import AutoImageProcessor, AutoModel

        self.dev, self.m = device(), {}
        for tag, name, scale in self.MODELS:
            m = AutoModel.from_pretrained(name)
            m = getattr(m, "vision_model", m).to(self.dev).eval()
            self.m[tag] = (AutoImageProcessor.from_pretrained(name), m, scale)

    def __call__(self, heads: list[tuple[Image.Image, Image.Image]]) -> dict[str, np.ndarray]:
        import torch

        out = {}
        for tag, (proc, m, scale) in self.m.items():
            ims = [h[scale] for h in heads]
            for suffix, batch in (("", ims), ("_flip", [ImageOps.mirror(i) for i in ims])):
                F = []
                with torch.no_grad():
                    for j in range(0, len(batch), 32):
                        t = proc(images=batch[j:j + 32], return_tensors="pt").to(self.dev)
                        o = m(**t)
                        F.append(torch.cat([o.pooler_output, o.last_hidden_state.mean(1)], 1).float().cpu().numpy())
                out[tag + suffix] = np.concatenate(F) if F else np.zeros((0, 1536))
        return out


class HeadModel:
    """Small linear classifiers stored as plain numbers, so no pickle files are needed."""

    def __init__(self, path: Path | str):
        self.z = dict(np.load(path))

    def score(self, f: dict[str, np.ndarray], what: str) -> np.ndarray:
        s = 0
        for tag in ("dino", "clip"):
            w, b, mu, sd, unit = (self.z[f"{what}_{tag}_{k}"] for k in ("w", "b", "mu", "sd", "unit"))
            s = s + sum(((f[tag + x] - mu) / sd) @ w + b for x in ("", "_flip")) / 2 / unit
        a, c = self.z[f"{what}_platt"]
        return 1 / (1 + np.exp(-(a * s + c)))


class Analyser:
    """The whole eye: one picture in, two-wheelers with people, roles and helmet chances out."""

    def __init__(self):
        self.find, self.describe = Finder(), Describer()
        self.model = HeadModel(Path(__file__).with_name("weights.npz"))

    def __call__(self, im: Image.Image) -> list[Vehicle]:
        vs = self.find.vehicles(im)
        self.find.people(im, vs)
        people = [p for v in vs for p in v.people]
        if people:
            f = self.describe([head_crops(im, p) for p in people])
            for p, a, b in zip(people, self.model.score(f, "no"), self.model.score(f, "read")):
                p.p_no, p.p_read = float(a), float(b)
        return vs


def ai_count(v: Vehicle | dict, role: str | None = None) -> tuple[float, float]:
    """(people, people without a helmet) on one vehicle. Heads count by how readable they are."""
    people = v["people"] if isinstance(v, dict) else [p.__dict__ for p in v.people]
    people = [p for p in people if role in (None, p["role"])]
    return sum(p["p_read"] for p in people), sum(p["p_read"] * p["p_no"] for p in people)


def to_json(vs: list[Vehicle]) -> list[dict]:
    r = lambda t: [round(float(x), 1) for x in t]
    return [dict(box=r(v.box), conf=round(v.conf, 3), people=[
        dict(role=p.role, head=r(p.head), conf=round(p.conf, 3),
             p_no=None if p.p_no is None else round(float(p.p_no), 4),
             p_read=None if p.p_read is None else round(float(p.p_read), 4)) for p in v.people]) for v in vs]
