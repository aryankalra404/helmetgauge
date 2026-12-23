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
NEAR = .4  # seconds. After a longer gap a new track is started, and joined to the old one if it fits
LOST = 2.5  # seconds a two-wheeler may be hidden before its track ends
BIN = .5  # at most one stored look for each half second
SAME = .85  # how alike the colours must be to join two finds after a gap
COLOUR = 3.0  # how much different colours count against a pairing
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
        b[:2] += v[:2] * ahead
        b[2:] = np.maximum(b[2:] + np.clip(v[2:] * ahead, -.3 * b[2:], .3 * b[2:]), 8)
        return tuple(b)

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
    def moved(self) -> float:
        """How far it went along the road, in its own heights. 0 if the camera itself moved a lot: then we cannot tell."""
        h = np.median([b[3] for b in self.boxes])
        if np.ptp(np.array(self.camera), axis=0).max() > .5 * h:
            return 0.0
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


def _fits(a: Track, k: Track) -> float:
    """How badly k would continue a after a gap. Below 1 it fits: right place, right size, right direction, same colours."""
    gap = k.times[0] - a.times[-1]
    if gap <= 0:
        return 9.0
    (x, y, w, h), (X, Y, W, H) = a.boxes[-1], k.boxes[0]
    if min(h, H) / max(h, H) < .55 or alike(a.colours, k.colours) < SAME:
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
        for keep_speed in (True, False):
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
    def __init__(self, start: float = .35, keep: float = .25):
        self.start, self.keep, self.live, self.n = start, keep, [], 0

    def step(self, t: float, found: list[tuple], im: Image.Image | None = None, camera=(0.0, 0.0)) -> list[Track]:
        """Take the finds of one moment: (box, how sure) or (box, how sure, colours). Returns the tracks that ended."""
        a = np.asarray(im) if im is not None else None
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
        return done

    def end(self) -> list[Track]:
        done, self.live = self.live, []
        return done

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


def together(looks: list[Vehicle], moved: float = 0.0) -> dict | None:
    """One answer from several looks at the same two-wheeler, in the form of vision.to_json for one vehicle."""
    looks = [v for v in looks if v.people]
    if not looks:
        return None
    lo = lambda p: np.log(np.clip(p, .01, .99) / (1 - np.clip(p, .01, .99)))
    up = lambda z: float(1 / (1 + np.exp(-z)))
    ridden = up(np.mean([lo(v.p_ridden) for v in looks]))
    if moved > 1.5 and ridden > .3:  # parked two-wheelers do not travel
        ridden = max(ridden, .97)
    two = up(np.mean([lo(v.p_two if len(v.people) > 1 else .02) for v in looks]))

    def join(P, main):
        """Looks that can be read count more. The chance that a head can be read is that of the best look."""
        w = np.array([p.p_read for p in P]) ** 2 + 1e-3
        mean = lambda key: up((w * lo(np.array([getattr(p, key) for p in P]))).sum() / w.sum())
        b = P[int(np.argmax([p.p_read for p in P]))]
        return dict(role=b.role, main=main, head=[round(float(t), 1) for t in b.head], conf=round(float(b.conf), 3),
                    p_no=round(mean("p_no"), 4), p_no_behind=round(mean("p_no_behind"), 4), p_read=round(max(p.p_read for p in P), 4))

    alone = [next(p for p in v.people if p.main) for v in looks]
    pairs = [v for v in looks if len(v.people) > 1]
    if pairs and two > .02:
        people = [join([v.people[0] for v in pairs], False), join([v.people[1] for v in pairs], False)]
        people[0]["role"], people[1]["role"] = "driver", "passenger"
        single = join(alone, True) | dict(role="driver")
    else:
        people, single, two = [], join(alone, True) | dict(role="driver"), 0.0
    return dict(people=people, single=single, p_ridden=round(ridden, 4), p_two=round(two, 4))


def count_of(j: dict, role: str | None = None) -> tuple[float, float]:
    """(people, people without a helmet) for one followed two-wheeler, as expected numbers."""
    a = np.zeros(2)
    see = lambda p, key: np.array([p["p_read"], p["p_read"] * p[key]])
    if role in (None, "driver"):
        a += (1 - j["p_two"]) * see(j["single"], "p_no")
        if j["people"]:
            a += j["p_two"] * see(j["people"][0], "p_no")
    if role in (None, "passenger") and j["people"]:
        a += j["p_two"] * see(j["people"][1], "p_no_behind")
    return tuple(float(j["p_ridden"] * x) for x in a)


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
    """How far the whole picture has shifted since the start, from the still parts of the scene."""

    W = 320

    def __init__(self):
        self.last, self.at = None, np.zeros(2)

    def __call__(self, im: Image.Image) -> tuple[float, float]:
        import cv2

        s = im.width / self.W
        g = np.float32(im.convert("L").resize((self.W, max(8, round(im.height / s))), Image.BILINEAR))
        if self.last is not None:
            win = cv2.createHanningWindow(g.shape[::-1], cv2.CV_32F)
            (dx, dy), sure = cv2.phaseCorrelate(self.last, g, win)
            if sure > .08 and np.hypot(dx, dy) > .3:  # smaller shifts are noise and would add up
                self.at = self.at + np.array([dx, dy]) * s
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


def real(k: Track) -> bool:
    return len(k.times) >= MIN_SEEN and k.height >= MIN_HEIGHT and bool(k.looks)
