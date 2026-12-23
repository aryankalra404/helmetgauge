"""Camera frame in, list of two-wheelers with their riders out.

Find the two-wheelers -> one model looks at each of them and gives the chances: is it ridden, by how many, who has no helmet
(riders.py). Everything is counted as chances, not as yes or no.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from .riders import RiderModel, count_of, together

MIN_HEIGHT = 140  # two-wheelers smaller than this (pixels) are too far away to read
TWO_WHEELER_URL = "https://huggingface.co/iisc-aim/UVH-26/resolve/main/weights/YOLOv11-S/UVH-26-MV-YOLOv11-S.pt"
CLOSE = .25  # taller than this part of the picture = close to the camera, worth a second look
MODEL_DIR = Path(os.environ.get("HELMETGAUGE_MODELS", Path.home() / ".cache" / "helmetgauge"))


# For a plain yes or no about one rider. The wearing rate does not use it: that adds up the chances themselves.
NO_HELMET_LINE = .5


@dataclass
class Vehicle:
    box: tuple[float, float, float, float]  # x, y, width, height
    conf: float
    says: dict[str, float] | None = None  # the chances, see riders.ASKS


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


class Finder:
    """Finds two-wheelers. No helmet decision yet."""

    def __init__(self):
        from ultralytics import YOLO

        self.dev = device()
        self.bikes = YOLO(_weights("UVH-26-MV-YOLOv11-S.pt", TWO_WHEELER_URL))
        self.bike_class = [k for k, v in self.bikes.names.items() if v == "Two-wheeler"]

    def _boxes(self, im: Image.Image, size: int, conf: float) -> list[Vehicle]:
        r = self.bikes.predict(im, imgsz=size, conf=conf, classes=self.bike_class, device=self.dev, verbose=False)[0]
        return [Vehicle((float(x1), float(y1), float(x2 - x1), float(y2 - y1)), float(c))
                for (x1, y1, x2, y2), c in zip(r.boxes.xyxy.cpu().numpy(), r.boxes.conf.cpu().numpy())]

    def vehicles(self, im: Image.Image, conf=0.1, min_height=MIN_HEIGHT) -> list[Vehicle]:
        near = [v for v in self._boxes(im, 320, .35) if v.box[3] >= CLOSE * im.height]
        out: list[Vehicle] = []
        for v in with_close(self._boxes(im, 640, conf), near):
            if v.box[3] >= min_height and all(_iou(v.box, o.box) < 0.6 for o in out):
                out.append(v)
        return out


def with_close(found: list[Vehicle], near: list[Vehicle]) -> list[Vehicle]:
    """The usual look misses riders right in front of the camera, or boxes the bike without the head. A look at a smaller
    picture sees them whole: add those it alone found, and take its box where that is clearly taller."""
    out = list(found)
    for v in near:
        same = [o for o in out if _iou(o.box, v.box) > .4]
        if not same or max(o.box[3] for o in same) * 1.12 < v.box[3]:
            out = [o for o in out if all(o is not s for s in same)] + [v]
    return sorted(out, key=lambda v: -v.conf)


class Analyser:
    """The whole eye: one picture in, two-wheelers with their chances out."""

    def __init__(self):
        self.find, self.riders = Finder(), RiderModel()

    def __call__(self, im: Image.Image) -> list[Vehicle]:
        vs = self.find.vehicles(im)
        for v, z in zip(vs, self.riders([(im, v.box) for v in vs])):
            v.says = together(z, self.riders.fit)
        return vs


def ai_count(v: Vehicle, role: str | None = None) -> tuple[float, float]:
    """(people, people without a helmet) on one vehicle, as expected numbers."""
    return count_of(v.says, role)


def to_json(v: Vehicle) -> dict:
    return dict(box=[round(float(x), 1) for x in v.box], conf=round(v.conf, 3)) | {k: round(p, 4) for k, p in v.says.items()}
