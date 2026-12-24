"""Follow each two-wheeler through a video from a fixed camera, so that every rider is counted once.

find two-wheelers several times a second -> join them into tracks -> keep a few good looks at each one, spread over time
-> judge every look -> put the looks together into one answer per two-wheeler.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image

from .vision import MIN_HEIGHT, Vehicle, _iou

RATE = 8.0  # looks for two-wheelers this many times a second
LOOKS = 5  # judged looks for each two-wheeler
AWAY = .8  # seconds that such a guess can be trusted
DEPTH = .1  # a height that changes by more than about 10% in .7 s means riding away or towards us
NEAR = .4  # seconds. After a longer gap a new track is started, and joined to the old one if it fits
LOST = 2.5  # seconds a two-wheeler may be hidden before its track ends
BIN = .5  # at most one stored look for each half second
SAME = .85  # how alike the colours must be to join two finds after a gap
COLOUR = 3.0  # how much different colours count against a pairing
TURN, SWING = .6, .35  # leaving and coming back at the edge: this far (in its own heights) within this many seconds, both ways
FAST = .8  # heights a second. Faster than this, a two-wheeler cannot have stopped by the next look
MIN_SEEN = 3  # found fewer times than this = a false find


@dataclass
class Look:
    t: float
    im: Image.Image  # part of the frame around the vehicle
    vehicle: Vehicle  # box inside that part
    quality: float


@dataclass
class Track:
    id: int
    times: list[float] = field(default_factory=list)
    boxes: list[tuple] = field(default_factory=list)
    confs: list[float] = field(default_factory=list)
    looks: dict[int, Look] = field(default_factory=dict)  # best look in each half second
    camera: list[tuple] = field(default_factory=list)  # how far the whole picture had shifted at that moment
    colours: np.ndarray | None = None  # what it looks like, a slow average
    joined: bool = False  # checked against the tracks lost before it

    def add(self, t, box, conf, camera=(0.0, 0.0), colours=None):
        if colours is not None:
            self.colours = colours if self.colours is None else .8 * self.colours + .2 * colours
        self.camera.append(tuple(camera))
        self.times.append(t)
        self.boxes.append(tuple(float(x) for x in box))
        self.confs.append(float(conf))

    def expect(self, t, camera=(0.0, 0.0), keep_speed: bool = True) -> tuple:
        """Where the box should be now, if it kept its speed or if it stopped."""
        b = np.array(self.boxes[-1])
        b[:2] += np.array(camera) - self.camera[-1]
        k = next((k for k in range(len(self.times) - 2, -1, -1) if self.times[-1] - self.times[k] >= .7), 0)
        dt = self.times[-1] - self.times[k]
        if dt <= 0 or not keep_speed:
            return tuple(b)
        v = (np.array(self.boxes[-1]) - self.boxes[k]) / dt
        v[:2] -= (np.array(self.camera[-1]) - self.camera[k]) / dt
        ahead = t - self.times[-1]
        h0, h1 = self.boxes[k][3], self.boxes[-1][3]
        if abs(np.log(h1 / h0)) > DEPTH:
            # Riding away or towards us. At a steady speed 1/height changes evenly, and the middle moves in step with the
            # height, so on screen it slows down as it gets smaller.
            grow = float(np.clip(1 / max(1 + (1 - h1 / h0) / dt * ahead, .1), .5, 1.8))
            went = v[:2] * dt + (np.array(self.boxes[-1][2:]) - self.boxes[k][2:]) / 2  # of its middle
            mid = b[:2] + b[2:] / 2 + went / (h1 - h0) * (h1 * grow - h1)
            size = b[2:] * grow
            return tuple(np.concatenate([mid - size / 2, size]))
        b[:2] += v[:2] * ahead
        b[2:] = np.maximum(b[2:] + np.clip(v[2:] * ahead, -.3 * b[2:], .3 * b[2:]), 8)
        return tuple(b)

    @property
    def depth(self) -> bool:
        k = next((k for k in range(len(self.times) - 2, -1, -1) if self.times[-1] - self.times[k] >= .7), 0)
        return abs(np.log(self.boxes[-1][3] / self.boxes[k][3])) > DEPTH

    def speed(self, first: bool) -> np.ndarray:
        """Pixels a second at the start or at the end of the track, without the camera's own movement."""
        n = len(self.times)
        a, b = (0, min(n - 1, 5)) if first else (max(0, n - 6), n - 1)
        dt = self.times[b] - self.times[a]
        c = [np.array([x + w / 2, y + h / 2]) - self.camera[k] for k in (a, b) for x, y, w, h in [self.boxes[k]]]
        return (c[1] - c[0]) / dt if dt > .15 else np.zeros(2)

    def carry_on(self, k: Track) -> None:
        """k turned out to be the same two-wheeler, seen again after a gap."""
        for a in ("times", "boxes", "confs", "camera"):
            getattr(self, a).extend(getattr(k, a))
        for s, q in k.looks.items():
            if s not in self.looks or self.looks[s].quality < q.quality:
                self.looks[s] = q
        if k.colours is not None:
            self.colours = k.colours if self.colours is None else (self.colours + k.colours) / 2

    @property
    def camera_moved(self) -> bool:
        return bool(np.ptp(np.array(self.camera), axis=0).max() > .5 * np.median([b[3] for b in self.boxes]))

    @property
    def moved(self) -> float:
        """How far it went along the road, in its own heights. 0 if the camera itself moved a lot: then we cannot tell."""
        if self.camera_moved:
            return 0.0
        h = np.median([b[3] for b in self.boxes])
        c = np.array([(x + w / 2, y + h / 2) for x, y, w, h in self.boxes]) - np.array(self.camera)
        return float(np.linalg.norm(c - c[0], axis=1).max() / h)

    @property
    def height(self) -> float:
        return float(max(b[3] for b in self.boxes))


def colours_of(im: np.ndarray, box) -> np.ndarray:
    """How much of each colour is in the upper and in the lower half of the box, without its outer edges."""
    import cv2

    x, y, w, h = box
    out = []
    for a, b in ((0, .5), (.5, 1)):
        c = im[int(max(0, y + a * h)):int(y + b * h) + 1, int(max(0, x + .15 * w)):int(x + .85 * w) + 1]
        c = cv2.resize(c, (24, 24), interpolation=cv2.INTER_AREA) if c.size else np.zeros((24, 24, 3), np.uint8)
        c = cv2.cvtColor(c, cv2.COLOR_RGB2LAB)
        c[..., 1:] = np.clip(c[..., 1:], 88, 167)  # strong colours go in the outer bins
        g = cv2.calcHist([c], [0, 1, 2], None, [6, 8, 8], [0, 256, 88, 168, 88, 168])
        g = cv2.GaussianBlur(g.reshape(6, 64), (1, 3), 0).ravel()
        out.append(g / max(g.sum(), 1e-6))
    return np.concatenate(out) / 2


def alike(a, b) -> float:
    """1 = the same colours, 0 = nothing in common."""
    return 1.0 if a is None or b is None else float(np.sqrt(a * b).sum())


def parts(k: Track, width: float) -> list[Track]:
    """One rider leaves the picture and another comes in at the same edge a moment later: that is two riders, not one.
    It shows as a box at the left or right edge that shrinks away to it and then grows back in."""
    t, B, h = np.array(k.times), np.array(k.boxes), k.height
    for side in (0, 1):
        at_edge = B[:, 0] < 4 if side == 0 else B[:, 0] + B[:, 2] > width - 4
        inside = B[:, 0] + B[:, 2] if side == 0 else width - B[:, 0]  # how far into the picture it reaches
        for i in np.where(at_edge)[0]:
            i = int(i)
            a, b = (t >= t[i] - TURN) & (t <= t[i]), (t > t[i]) & (t <= t[i] + TURN + .13)
            if a.sum() < 3 or b.sum() < 3 or inside[i] > inside[a | b].min():
                continue
            if inside[a][0] - inside[i] > SWING * h and inside[b][-1] - inside[i] > SWING * h:
                return [_cut(k, 0, i + 1)] + parts(_cut(k, i + 1, len(t)), width)
    return [k]


def _cut(k: Track, a: int, b: int) -> Track:
    q = Track(k.id, k.times[a:b], k.boxes[a:b], k.confs[a:b], {}, k.camera[a:b], k.colours, k.joined)
    q.looks = {s: v for s, v in k.looks.items() if q.times[0] - 1e-6 <= v.t <= q.times[-1] + 1e-6}
    return q


def _fits(a: Track, k: Track) -> float:
    """How badly k would continue a after a gap. Below 1 it fits: right place, right size, right direction, same colours."""
    gap = k.times[0] - a.times[-1]
    if gap <= 0:
        return 9.0
    (x, y, w, h), (X, Y, W, H) = a.boxes[-1], k.boxes[0]
    if alike(a.colours, k.colours) < SAME:
        return 9.0
    if gap <= AWAY and a.depth and len(a.times) >= 4:  # riding away or towards us: compare with where it should be by now
        e = a.expect(k.times[0], k.camera[0])
        off = np.hypot(e[0] + e[2] / 2 - X - W / 2, e[1] + e[3] / 2 - Y - H / 2) / max(e[3], H)
        if min(e[3], H) / max(e[3], H) > .7 and off < .6:
            return float(off + (1 - alike(a.colours, k.colours)) * 1.5 + .1 * gap)
    if min(h, H) / max(h, H) < .55:
        return 9.0
    size, u, v = max(h, H), a.speed(False), k.speed(True)
    went = np.array([X + W / 2, Y + H / 2]) - k.camera[0] - np.array([x + w / 2, y + h / 2]) + a.camera[-1]
    if np.linalg.norm(u - v) / size > 2.5:
        return 9.0
    off = min(np.linalg.norm(went - s * gap) for s in (u, v, (u + v) / 2)) / size
    return float(off / (.35 + .4 * gap) * .6 + (1 - alike(a.colours, k.colours)) * 1.5 + .1 * gap)


def _match(tracks, boxes, t, camera, colours=None):
    """Pair tracks with boxes, best overlap first. A near miss still counts if the size and place agree."""
    if not tracks or not boxes:
        return []
    from scipy.optimize import linear_sum_assignment

    cost = np.full((len(tracks), len(boxes)), 10.0)
    for i, k in enumerate(tracks):
        gap = t - k.times[-1]
        if gap > NEAR + 1e-6:
            continue
        room = .35 + .4 * gap  # the longer it was hidden, the less sure we are where it is
        if len(k.times) == 1:  # speed not known yet; at 40 km/h a bike moves about 6.5 of its heights in a second
            room = max(room, min(6.5 * gap, 1.7))
        fast = np.linalg.norm(k.speed(False)) > FAST * k.boxes[-1][3]
        for keep_speed in (True,) if fast else (True, False):
            e = k.expect(t, camera, keep_speed)
            for j, b in enumerate(boxes):
                size = max(e[3], b[3])
                d = np.hypot(e[0] + e[2] / 2 - b[0] - b[2] / 2, e[1] + e[3] / 2 - b[1] - b[3] / 2) / size
                iou, ratio = _iou(e, b), min(e[3], b[3]) / size
                if (iou > .15 or d < room) and ratio > .55:
                    cost[i, j] = min(cost[i, j], 1 - iou + .5 * d + .3 * (1 - ratio) + gap / 2)
        for j in range(len(boxes)):
            if colours and cost[i, j] < 5:
                same = alike(k.colours, colours[j])
                # after a gap, or with little overlap, it must also look the same
                doubt = min(1.0, gap / .6 + (1 - _iou(k.boxes[-1], boxes[j])) * .5)
                cost[i, j] = 10 if same < SAME * doubt else cost[i, j] + COLOUR * (1 - same)
    a, b = linear_sum_assignment(cost)
    return [(i, j) for i, j in zip(a, b) if cost[i, j] < 5]


class Tracker:
    def __init__(self, start: float = .35, keep: float = .25, width: float = 0):
        self.start, self.keep, self.width, self.live, self.n = start, keep, width, [], 0

    def step(self, t: float, found: list[tuple], im: Image.Image | None = None, camera=(0.0, 0.0)) -> list[Track]:
        """Take the finds of one moment: (box, how sure) or (box, how sure, colours). Returns the tracks that ended."""
        a = np.asarray(im) if im is not None else None
        self.width = im.width if im is not None else self.width
        found = [(f[0], f[1], f[2] if len(f) > 2 else colours_of(a, f[0]) if a is not None else None) for f in found if f[1] >= self.keep]
        sure = [f for f in found if f[1] >= self.start]
        weak = [f for f in found if f[1] < self.start]
        left = list(self.live)
        for part in (sure, weak):  # sure finds first; weak ones may only carry on a track, never start one
            pairs = _match(left, [f[0] for f in part], t, camera, [f[2] for f in part])
            for i, j in pairs:
                left[i].add(t, *part[j][:2], camera, part[j][2])
            got, used = {i for i, _ in pairs}, {j for _, j in pairs}
            left = [k for i, k in enumerate(left) if i not in got]
            if part is sure:
                new = [p for j, p in enumerate(part) if j not in used]
        for b, c, look in new:
            if all(_iou(b, k.boxes[-1]) < .6 for k in self.live if k.times[-1] == t):
                self.n += 1
                k = Track(self.n)
                k.add(t, b, c, camera, look)
                self.live.append(k)
        if im is not None:
            now = [k for k in self.live if k.times[-1] == t]
            for k in now:
                self._look(k, t, im, [o.boxes[-1] for o in now if o is not k])
        for k in [k for k in self.live if k.times[-1] == t and not k.joined and t - k.times[0] >= .4]:
            k.joined = True  # it has shown where it is going: is it somebody we lost a moment ago?
            old = [(_fits(a, k), a) for a in self.live if t - a.times[-1] > .2]
            if old and (best := min(old, key=lambda q: q[0]))[0] < 1:
                best[1].carry_on(k)
                self.live.remove(k)
        done = [k for k in self.live if t - k.times[-1] > LOST]
        self.live = [k for k in self.live if t - k.times[-1] <= LOST]
        return self._ended(done)

    def end(self) -> list[Track]:
        done, self.live = self.live, []
        return self._ended(done)

    def _ended(self, done: list[Track]) -> list[Track]:
        return [q for k in done for q in (parts(k, self.width) if self.width else [k])]

    @staticmethod
    def _look(k: Track, t, im, others):
        x, y, w, h = k.boxes[-1]
        if h < MIN_HEIGHT:
            return
        cut = x < 4 or x + w > im.width - 4 or y < 4 or y + h > im.height - 4
        # hidden behind something nearer: a vehicle lower in the picture that covers this one
        hidden = max((max(0, min(x + w, a + c) - max(x, a)) * max(0, min(y + h, b + d) - max(y, b)) / (w * h)
                      for a, b, c, d in others if b + d > y + h), default=0)
        q = min(h, 400) * k.confs[-1] * (1 - hidden) * (.4 if cut else 1)
        slot = int(t / BIN)
        if slot in k.looks and k.looks[slot].quality >= q:
            return
        m = .6 * max(w, h)
        X = (int(max(0, x - m)), int(max(0, y - m)), int(min(im.width, x + w + m)), int(min(im.height, y + h + m)))
        k.looks[slot] = Look(t, im.crop(X), Vehicle((x - X[0], y - X[1], w, h), k.confs[-1]), q)
        if len(k.looks) > 40:  # somebody waiting for minutes: drop the poorest
            del k.looks[min(k.looks, key=lambda s: k.looks[s].quality)]


def best_looks(k: Track, n: int = LOOKS) -> list[Look]:
    """Good looks that are apart in time: the best one from each part of the track."""
    L = [k.looks[s] for s in sorted(k.looks)]
    if len(L) <= n:
        return L
    return [max((L[i] for i in part), key=lambda q: q.quality) for part in np.array_split(np.arange(len(L)), n)]


def moments(path: Path, rate: float = RATE):
    """(seconds, picture) several times a second."""
    import cv2

    v = cv2.VideoCapture(str(path))
    fps, k, nxt = v.get(cv2.CAP_PROP_FPS) or 25, 0, 0.0
    while v.grab():
        t = k / fps
        if t + 1e-6 >= nxt:
            ok, im = v.retrieve()
            if ok:
                yield t, Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
            nxt += 1 / rate
        k += 1
    v.release()


class Camera:
    """How far the whole picture has shifted since the start. Points all over the picture each say how far they moved, and the
    largest group that agrees wins. So bright cars on a dark road cannot pass for a moving camera."""

    W, CELL = 640, 40

    def __init__(self):
        import cv2

        self.last, self.at, self.even = None, np.zeros(2), cv2.createCLAHE(4, (8, 8))  # evens out the light, for the dark parts

    def _points(self) -> np.ndarray:
        import cv2

        (h, w), c, out = self.last.shape, self.CELL, []
        for y in range(0, h - c + 1, c):
            for x in range(0, w - c + 1, c):
                q = cv2.goodFeaturesToTrack(self.last[y:y + c, x:x + c], 2, .05, 8)
                if q is not None:
                    out += [(a + x, b + y) for a, b in q[:, 0]]
        return np.float32(out).reshape(-1, 1, 2)

    def _shift(self, now: np.ndarray) -> np.ndarray:
        import cv2

        p, look = self._points(), dict(winSize=(21, 21), maxLevel=3)
        if len(p) < 20:
            return np.zeros(2)
        q, ok, _ = cv2.calcOpticalFlowPyrLK(self.last, now, p, None, **look)
        back, ok2, _ = cv2.calcOpticalFlowPyrLK(now, self.last, q, None, **look)  # a point must also find its way back
        good = (ok[:, 0] & ok2[:, 0]).astype(bool) & (np.linalg.norm((back - p)[:, 0], axis=1) < 1)
        d = (q - p)[good, 0]
        if len(d) < 20:
            return np.zeros(2)
        agree = np.linalg.norm(d[:, None] - d[None], axis=2) < 1
        return np.median(d[agree[agree.sum(1).argmax()]], axis=0)

    def __call__(self, im: Image.Image) -> tuple[float, float]:
        s = im.width / self.W
        g = self.even.apply(np.asarray(im.convert("L").resize((self.W, max(self.CELL, round(im.height / s))), Image.BILINEAR)))
        if self.last is not None and self.last.shape == g.shape:
            d = self._shift(g)
            if np.hypot(*d) > .3:  # smaller shifts are noise and would add up
                self.at = self.at + d * s
        self.last = g
        return float(self.at[0]), float(self.at[1])


def follow(path, finder, rate: float = RATE, say=lambda m: None):
    """Yield finished tracks one by one, so that long videos do not fill the memory. Takes a video or (seconds, picture) pairs."""
    T, C = Tracker(), Camera()
    for t, im in moments(path, rate) if isinstance(path, (str, Path)) else path:
        boxes = [(v.box, v.conf) for v in finder.vehicles(im, min_height=60)]
        yield from T.step(t, boxes, im, C(im))
        say(t)
    yield from T.end()


# How far each fact speaks against "a rider passing by": found by comparing tracks with labelled ones (research/29_real_riders.py).
FACTS = dict(ridden=.42, still_long=-.99, still_short=-2.38, brief=-1.75, unsure=-2.90, start=.37)


def facts(k: Track) -> dict[str, bool]:
    """What following it tells us. A camera that moves cannot say who stood still."""
    seconds, still = k.times[-1] - k.times[0], k.moved < .5 and not k.camera_moved
    return dict(still_long=still and seconds >= 2, still_short=still and seconds < 2, brief=seconds < .55, unsure=max(k.confs) < .6)


def passing(ridden: float, f: dict[str, bool]) -> float:
    """Chance that this track is one rider passing by, and not a parked bike, a piece of another track or a mistake."""
    r = min(max(ridden, .001), .999)
    z = FACTS["start"] + FACTS["ridden"] * np.log(r / (1 - r)) + sum(FACTS[a] for a, yes in f.items() if yes)
    return float(1 / (1 + np.exp(-z)))


def real(k: Track) -> bool:
    return len(k.times) >= MIN_SEEN and k.height >= MIN_HEIGHT and bool(k.looks)
