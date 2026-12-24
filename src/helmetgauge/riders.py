"""One model that looks once at a whole two-wheeler and answers seven questions about who is on it.

It is a small DINOv2 (Meta, Apache 2.0) trained further on labelled two-wheelers from India and Myanmar.
Every answer is a chance, not a yes or no. Several looks at one two-wheeler are put together by `together`.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

ASKS = ("ridden", "two", "more", "no_driver", "no_behind", "read_driver", "read_behind")
#        anybody   a second  a third  driver no    passenger no  can the driver's head / a passenger's be read
GREY = (124, 116, 104)
WEIGHTS = Path(__file__).with_name("riders.safetensors")


def view(im: Image.Image, box, size: int, low: float = .74) -> Image.Image:
    """The upper part of the two-wheeler (down to `low` of its height), with a little room around it, on a square."""
    x, y, w, h = box
    X = (x - .08 * w, y - .14 * h, x + 1.08 * w, y + low * h)
    s = size / max(X[2] - X[0], X[3] - X[1])
    q, cx, cy = size / 2 / s, (X[0] + X[2]) / 2, (X[1] + X[3]) / 2
    if s > .8:
        c = im.transform((size, size), Image.AFFINE, (1 / s, 0, cx - q, 0, 1 / s, cy - q), Image.BICUBIC, fillcolor=GREY)
    else:
        c = im.crop(tuple(int(t) for t in (cx - q, cy - q, cx + q, cy + q))).resize((size, size), Image.BILINEAR)
    a, b = max(0, int((X[0] - cx + q) * s)), max(0, int((X[1] - cy + q) * s))
    m = Image.new("L", (size, size), 0)
    m.paste(255, (a, b, size - a, size - b))
    return Image.composite(c, Image.new("RGB", c.size, GREY), m)


def network(config: dict):
    """The model itself, empty. Kept here so that training and the app use exactly the same one."""
    import torch
    from torch import nn
    from transformers import Dinov2Config, Dinov2Model

    class Net(nn.Module):
        def __init__(self):
            super().__init__()
            self.body = Dinov2Model(Dinov2Config(**config))
            d = config["hidden_size"]
            self.look = nn.Parameter(torch.randn(len(ASKS), d) * .02)
            self.at = nn.MultiheadAttention(d, 6, batch_first=True)
            self.norm = nn.LayerNorm(d)
            self.out = nn.Parameter(torch.zeros(len(ASKS), d))
            self.bias = nn.Parameter(torch.zeros(len(ASKS)))
            self.register_buffer("mu", torch.tensor([.485, .456, .406])[:, None, None])
            self.register_buffer("sd", torch.tensor([.229, .224, .225])[:, None, None])

        def forward(self, x):
            h = self.body((x - self.mu) / self.sd, interpolate_pos_encoding=True).last_hidden_state
            q = self.look[None].expand(len(x), -1, -1)  # each question looks where it needs to
            return (self.norm(q + self.at(q, h, h, need_weights=False)[0]) * self.out).sum(-1) + self.bias

    return Net()


class RiderModel:
    def __init__(self, path: Path = WEIGHTS):
        from safetensors import safe_open

        from .vision import device

        with safe_open(str(path), "pt") as f:
            meta = f.metadata()
            state = {k: f.get_tensor(k).float() for k in f.keys()}
        self.size, self.low = int(meta["size"]), float(meta.get("low", .74))
        self.fit, self.dev = np.array(json.loads(meta["fit"])), device()
        self.net = network(json.loads(meta["config"]))
        self.net.load_state_dict(state)
        self.net.to(self.dev).eval()

    def __call__(self, looks: list[tuple[Image.Image, tuple]]) -> np.ndarray:
        """(picture, box) in, one row of seven log-odds for each out. The mirror image is asked too."""
        import torch

        out = []
        for k in range(0, len(looks), 32):
            x = np.stack([np.asarray(view(im, b, self.size, self.low), np.float32) for im, b in looks[k:k + 32]]).transpose(0, 3, 1, 2) / 255
            with torch.no_grad():
                x = torch.from_numpy(x).to(self.dev)
                out.append(((self.net(x) + self.net(x.flip(3))) / 2).float().cpu().numpy())
        return np.concatenate(out) if out else np.zeros((0, len(ASKS)))


def together(z: np.ndarray, fit: np.ndarray) -> dict[str, float]:
    """One answer from one or more looks (rows of log-odds) at the same two-wheeler, as chances."""
    z = np.asarray(z, float).reshape(-1, len(ASKS))
    m = z.mean(0)
    for no, read in ((3, 5), (4, 6)):  # looks in which the head can be read count more
        w = 1 / (1 + np.exp(-z[:, read])) ** 2 + 1e-3
        m[no] = w @ z[:, no] / w.sum()
        m[read] = z[:, read].max()
    a, more, b = fit.T
    p = 1 / (1 + np.exp(-np.clip((a + more * np.log(len(z))) * m + b, -30, 30)))
    return dict(zip(ASKS, (float(t) for t in p)))


def people(p: dict) -> float:
    """How many people are on it, as an expected number."""
    return p["ridden"] * (1 + p["two"] * (1 + p["more"]))


def count_of(p: dict, role: str | None = None) -> tuple[float, float]:
    """(people whose head can be read, people without a helmet) on one two-wheeler, as expected numbers."""
    a = np.zeros(2)
    if role in (None, "driver"):
        a += p["read_driver"] * np.array([1, p["no_driver"]])
    if role in (None, "passenger"):
        a += p["two"] * (1 + p["more"]) * p["read_behind"] * np.array([1, p["no_behind"]])
    return tuple(float(p["ridden"] * t) for t in a)
