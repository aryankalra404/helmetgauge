"""Camera frame in, list of two-wheelers with their riders out.

Steps: find two-wheelers -> find the two likeliest people on each -> chance it is ridden, chance of a second rider
-> cut out heads -> describe each head with two image models -> small classifiers give the chance of "no helmet"
and of "can be read at all" -> decide who is driving. Everything is counted as chances, not as yes or no.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

MIN_HEIGHT = 140  # two-wheelers smaller than this (pixels) are too far away to read
TWO_WHEELER_URL = "https://huggingface.co/iisc-aim/UVH-26/resolve/main/weights/YOLOv11-S/UVH-26-MV-YOLOv11-S.pt"
MODEL_DIR = Path(os.environ.get("HELMETGAUGE_MODELS", Path.home() / ".cache" / "helmetgauge"))


# For a plain yes or no about one rider. About 1 rider in 4 has no helmet, so this line treats both mistakes alike.
# The wearing rate does not use it: that adds up the chances themselves.
NO_HELMET_LINE = .25


@dataclass
class Person:
    head: tuple[float, float, float]  # centre x, centre y, size, in frame pixels
    body: tuple[float, float, float, float]
    conf: float
    pose: list  # 17 x (x, y, confidence), in frame pixels
    role: str = "driver"
    p_no: float | None = None  # chance of no helmet
    p_no_behind: float | None = None  # the same, if this person is a passenger
    p_read: float | None = None  # chance the head can be read at all
    main: bool = True  # the clearest person on this vehicle


@dataclass
class Vehicle:
    box: tuple[float, float, float, float]  # x, y, width, height
    conf: float
    people: list[Person] = field(default_factory=list)  # driver first; at most two
    clues: list[float] = field(default_factory=list)  # how the people sit, used to judge "is there a second rider"
    p_ridden: float = 1.0
    p_two: float = 1.0  # chance of a second rider, if ridden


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
        self.pose = YOLO(_weights("yolo11x-pose.pt"))
        self.bike_class = [k for k, v in self.bikes.names.items() if v == "Two-wheeler"]

    def vehicles(self, im: Image.Image, conf=0.1, min_height=MIN_HEIGHT) -> list[Vehicle]:
        r = self.bikes.predict(im, imgsz=640, conf=conf, classes=self.bike_class, device=self.dev, verbose=False)[0]
        out: list[Vehicle] = []
        for (x1, y1, x2, y2), c in zip(r.boxes.xyxy.cpu().numpy(), r.boxes.conf.cpu().numpy()):
            b = (float(x1), float(y1), float(x2 - x1), float(y2 - y1))
            if b[3] >= min_height and all(_iou(b, v.box) < 0.6 for v in out):
                out.append(Vehicle(b, float(c)))
        return out

    def people(self, looks: list[tuple[Image.Image, Vehicle]]) -> None:
        """Find the people on each vehicle. Each vehicle comes with the picture it is in."""
        crops, origin = [], []
        for im, v in looks:
            x, y, w, h = v.box
            X = (int(max(0, x - .08 * w)), int(max(0, y - .1 * h)),
                 int(min(im.width, x + 1.08 * w)), int(min(im.height, y + 1.04 * h)))
            c = im.crop(X)
            s = 640 / max(c.size)
            crops.append(c.resize((max(1, int(c.width * s)), max(1, int(c.height * s))), Image.BICUBIC))
            origin.append((X[0], X[1], s))
        res = []
        for j in range(0, len(crops), 8):
            res += self.pose.predict(crops[j:j + 8], imgsz=640, conf=.03, iou=.7, device=self.dev, verbose=False)
        for v, r, c, o in zip([v for _, v in looks], res, crops, origin):
            B, C, K, KC = (t.cpu().numpy() for t in (r.boxes.xyxy, r.boxes.conf, r.keypoints.xy, r.keypoints.conf))
            pick, v.clues = _likeliest_two(c.size, B, C, KC)
            v.people = [_person(B[j], C[j], K[j], KC[j], o, c.width) for j in pick]
            for j, p in enumerate(v.people):
                p.main = j == 0
            v.people = [v.people[i] for i in order_people(v.people)]
            for j, p in enumerate(v.people):
                p.role = "passenger" if j else "driver"


def _likeliest_two(size, B, C, KC) -> tuple[list[int], list[float]]:
    """Pick the clearest person on the vehicle and the next likeliest, and note how they sit together."""
    W, H = size
    x1, y1, x2, y2 = B.T if len(B) else np.zeros((4, 0))
    w, h, cx = x2 - x1, y2 - y1, (x1 + x2) / 2
    ok = np.where((h > .2 * H) & (x2 > .2 * W) & (x1 < .8 * W) & (y2 > .3 * H) & (y1 < .5 * H))[0]
    if not len(ok):
        return [], [0.0] * 17
    score = w * h / W / H * (1 - np.abs(cx / W - .5)) * np.sqrt(C)
    ok = ok[np.argsort(-score[ok])]
    p = ok[0]
    clues = [len(ok), C[p], w[p] * h[p] / W / H, cx[p] / W, y1[p] / H, y2[p] / H, W / H]
    if len(ok) < 2:
        return [int(p)], [float(t) for t in clues + [0] * 10]
    q = ok[1]
    ix, iy = min(x2[p], x2[q]) - max(x1[p], x1[q]), min(y2[p], y2[q]) - max(y1[p], y1[q])
    clues += [C[q], w[q] * h[q] / (w[p] * h[p]), abs(cx[q] - cx[p]) / h[p], (y1[q] - y1[p]) / h[p],
              max(0, ix) * max(0, iy) / (w[q] * h[q]), h[q] / h[p], (y2[q] - y2[p]) / h[p],
              KC[q, :5].mean(), KC[q, 5:7].mean(), KC[q, 11:17].mean()]
    return [int(p), int(q)], [float(t) for t in clues]


def _person(b, conf, k, kc, origin, W) -> Person:
    """Guess where the head is from the face points, the shoulders and the body box."""
    ox, oy, s = origin
    x1, y1, x2, y2 = b
    w, h = x2 - x1, y2 - y1
    face, sh = kc[:5] > .3, kc[5:7] > .3
    hs = max(.30 * h if not sh.all() else 1.25 * abs(k[5, 0] - k[6, 0]), .26 * h)
    hs = min(hs, .42 * h, W)
    cx = k[:5][face][:, 0].mean() if face.any() else k[5:7][sh][:, 0].mean() if sh.any() else (x1 + x2) / 2
    return Person(tuple(float(t) for t in (ox + cx / s, oy + (y1 + .42 * hs) / s, hs / s)),
                  tuple(float(t) for t in (ox + x1 / s, oy + y1 / s, w / s, h / s)), float(conf),
                  [[float(ox + a / s), float(oy + b_ / s), float(q)] for (a, b_), q in zip(k, kc)])


def head_crops(im: Image.Image, p: Person) -> tuple[Image.Image, Image.Image]:
    cx, cy, s = p.head
    return tuple(im.crop((int(cx - q * s), int(cy - q * s), int(cx + q * s), int(cy + q * s)))
                 .resize((224, 224), Image.BICUBIC) for q in (.5, .85))


def vehicle_crop(im: Image.Image, v: Vehicle) -> Image.Image:
    x, y, w, h = v.box
    s, cx, cy = max(w * 1.16, h * 1.14), x + w / 2, y + .47 * h
    return im.crop((int(cx - s / 2), int(cy - s / 2), int(cx + s / 2), int(cy + s / 2))).resize((224, 224), Image.BICUBIC)


class Describer:
    """Turns pictures into numbers. Heads: DINOv2 (wide crop) and CLIP (tight crop). Whole vehicles: DINOv2."""

    MODELS = (("dino", "facebook/dinov2-base", 1), ("clip", "openai/clip-vit-base-patch16", 0))

    def __init__(self):
        from transformers import AutoImageProcessor, AutoModel

        self.dev, self.m = device(), {}
        for tag, name, scale in self.MODELS:
            m = AutoModel.from_pretrained(name)
            m = getattr(m, "vision_model", m).to(self.dev).eval()
            self.m[tag] = (AutoImageProcessor.from_pretrained(name), m, scale)

    def _run(self, tag, ims, skip=0, **kw) -> np.ndarray:
        import torch

        proc, m, _ = self.m[tag]
        F = []
        with torch.no_grad():
            for j in range(0, len(ims), 32):
                o = m(**proc(images=ims[j:j + 32], return_tensors="pt", **kw).to(self.dev))
                F.append(torch.cat([o.pooler_output, o.last_hidden_state[:, skip:].mean(1)], 1).float().cpu().numpy())
        return np.concatenate(F) if F else np.zeros((0, 1536))

    def __call__(self, heads: list[tuple[Image.Image, Image.Image]]) -> dict[str, np.ndarray]:
        out = {}
        for tag, (_, _, scale) in self.m.items():
            ims = [h[scale] for h in heads]
            out[tag], out[tag + "_flip"] = self._run(tag, ims), self._run(tag, [ImageOps.mirror(i) for i in ims])
        return out

    def vehicles(self, crops: list[Image.Image]) -> dict[str, np.ndarray]:
        kw = dict(skip=1, do_center_crop=False, size={"height": 224, "width": 224})
        return {"veh": self._run("dino", crops, **kw), "veh_flip": self._run("dino", [ImageOps.mirror(c) for c in crops], **kw)}


class HeadModel:
    """Small linear classifiers stored as plain numbers, so no pickle files are needed."""

    def __init__(self, path: Path | str):
        self.z = dict(np.load(path))

    def line(self, f: dict[str, np.ndarray], what: str) -> np.ndarray:
        s = 0
        for tag in ("dino", "clip"):
            if f"{what}_{tag}_w" not in self.z:
                continue
            w, b, mu, sd, unit = (self.z[f"{what}_{tag}_{k}"] for k in ("w", "b", "mu", "sd", "unit"))
            s = s + sum(((f[tag + x] - mu) / sd) @ w + b for x in ("", "_flip")) / 2 / unit
        return s

    def forest(self, X: np.ndarray) -> np.ndarray:
        """Average of many small decision trees, stored as plain lists of yes/no questions."""
        z, X = self.z, np.asarray(X, np.float32)
        at = np.repeat(z["forest_root"][None], len(X), 0)
        row = np.arange(len(X))[:, None]
        while (inner := z["forest_left"][at] >= 0).any():
            yes = X[row, np.maximum(z["forest_feature"][at], 0)] <= z["forest_cut"][at]
            at = np.where(inner, np.where(yes, z["forest_left"][at], z["forest_right"][at]), at)
        return z["forest_value"][at].mean(1)

    def score(self, f: dict[str, np.ndarray], what: str, *extra: np.ndarray, coef: str | None = None) -> np.ndarray:
        *k, c = self.z[coef or f"{what}_platt"]
        return 1 / (1 + np.exp(-(sum(a * s for a, s in zip(k, (self.line(f, what), *extra))) + c)))

    def riders(self, veh: dict[str, np.ndarray], clues: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Chance each vehicle is ridden, and chance of a second rider if it is."""
        f = {"dino": veh["veh"], "dino_flip": veh["veh_flip"]}
        q = np.clip(self.forest(clues), .02, .98)
        return self.score(f, "ridden"), self.score(f, "two", np.log(q / (1 - q)))


class Analyser:
    """The whole eye: one picture in, two-wheelers with people, roles and helmet chances out."""

    def __init__(self):
        self.find, self.describe = Finder(), Describer()
        self.model = HeadModel(Path(__file__).with_name("weights.npz"))

    def __call__(self, im: Image.Image) -> list[Vehicle]:
        vs = self.find.vehicles(im)
        self.judge([(im, v) for v in vs])
        return vs

    def judge(self, looks: list[tuple[Image.Image, Vehicle]]) -> None:
        """Find the people and fill in all the chances. Each vehicle comes with the picture it is in."""
        self.find.people(looks)
        people = [(im, p) for im, v in looks for p in v.people]
        if not people:
            return
        f = self.describe([head_crops(im, p) for im, p in people])
        say = (self.model.score(f, "no"), self.model.score(f, "no", coef="no_platt_passenger"), self.model.score(f, "read"))
        for (_, p), a, b, c in zip(people, *say):
            p.p_no, p.p_no_behind, p.p_read = float(a), float(b), float(c)
        r, two = self.model.riders(self.describe.vehicles([vehicle_crop(im, v) for im, v in looks]), np.array([v.clues for _, v in looks]))
        for (_, v), a, b in zip(looks, r, two):
            v.p_ridden, v.p_two = float(a), float(b) if len(v.people) > 1 else 0.0


def ai_count(v: Vehicle | dict, role: str | None = None) -> tuple[float, float]:
    """(people, people without a helmet) on one vehicle, as expected numbers.

    With chance p_two there are two riders: driver and passenger as ordered. Otherwise the clearest person is
    the driver, alone. Each head counts by how readable it is, and "nobody riding" removes the vehicle.
    """
    g = v.get if isinstance(v, dict) else lambda k, d=None: getattr(v, k, d)
    people = [p if isinstance(p, dict) else p.__dict__ for p in g("people")]
    if not people:
        return 0.0, 0.0
    ridden, two = g("p_ridden", 1.0), g("p_two", 1.0) if len(people) > 1 else 0.0
    seen = lambda p: np.array([p["p_read"], p["p_read"] * p["p_no"]])
    alone = next((p for p in people if p.get("main", True)), people[0])
    out = np.zeros(2)
    if role in (None, "driver"):
        out += (1 - two) * seen(alone) + (two * seen(people[0]) if two else 0)
    if role in (None, "passenger") and two:
        p = people[1]
        behind = p["p_no"] if p.get("p_no_behind") is None else p["p_no_behind"]
        out += two * np.array([p["p_read"], p["p_read"] * behind])
    return float(ridden * out[0]), float(ridden * out[1])


def to_json(vs: list[Vehicle]) -> list[dict]:
    r = lambda t: [round(float(x), 1) for x in t]
    return [dict(box=r(v.box), conf=round(v.conf, 3), p_ridden=round(v.p_ridden, 4), p_two=round(v.p_two, 4), people=[
        dict(role=p.role, main=p.main, head=r(p.head), conf=round(p.conf, 3),
             p_no=None if p.p_no is None else round(float(p.p_no), 4),
             p_no_behind=None if p.p_no_behind is None else round(float(p.p_no_behind), 4),
             p_read=None if p.p_read is None else round(float(p.p_read), 4)) for p in v.people]) for v in vs]
