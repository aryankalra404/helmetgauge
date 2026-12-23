"""Turn pictures or a video into survey units (needs the "vision" extra)."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PICTURES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
VIDEOS = {".mp4", ".mov", ".avi", ".mkv", ".m4v", ".webm"}


@dataclass
class Counted:
    units: list[dict] = field(default_factory=list)
    minutes: float = 0.0  # of video watched; still pictures cannot tell how many riders pass in an hour
    dark: list[bool] = field(default_factory=list)  # one for each picture looked at

    @property
    def share_dark(self) -> float:
        return sum(self.dark) / max(len(self.dark), 1)


DARK = 110  # the brighter quarter of a road picture starts here or lower: nearly always night (research/60_tell_night.py)


def is_dark(im: Image.Image) -> bool:
    """Night, or close to it. The sky and lit road decide, so dark clothes or shade do not."""
    h, n = im.resize((160, 90), Image.BILINEAR).convert("L").histogram(), 0
    for level in range(255, -1, -1):
        n += h[level]
        if n >= 160 * 90 / 4:
            return level < DARK
    return True


class _Light:
    """The finder, noting on the way how light each picture is."""

    def __init__(self, find, dark: list[bool]):
        self.find, self.dark = find, dark

    def vehicles(self, im, **more):
        self.dark.append(is_dark(im))
        return self.find.vehicles(im, **more)


def find_files(path: Path) -> list[Path]:
    files = [path] if path.is_file() else sorted(path.rglob("*"))
    return [f for f in files if f.suffix.lower() in PICTURES | VIDEOS and not f.name.startswith(".")]


def _hide(im: Image.Image, box) -> None:
    """Blur one part of a picture beyond reading."""
    x1, y1, x2, y2 = (int(t) for t in box)
    x1, y1, x2, y2 = max(0, x1), max(0, y1), min(im.width, x2), min(im.height, y2)
    if x2 - x1 > 2 and y2 - y1 > 2:
        c = im.crop((x1, y1, x2, y2))
        n = max(1, min(c.size) // 9)
        im.paste(c.resize((max(1, c.width // n), max(1, c.height // n)), Image.BOX).resize(c.size, Image.BICUBIC), (x1, y1))


def vehicle_picture(im: Image.Image, v, size: int = 360) -> Image.Image:
    """The vehicle for the human check. The part below the riders is blurred so that number plates cannot be read."""
    x, y, w, h = v.box
    c = im.crop((int(max(0, x - .08 * w)), int(max(0, y - .12 * h)), int(min(im.width, x + 1.08 * w)), int(min(im.height, y + 1.04 * h))))
    c.thumbnail((size, size), Image.LANCZOS)
    _hide(c, (0, c.height * .56, c.width, c.height))
    return c


def rider_strip(looks: list) -> Image.Image:
    """The clearest few looks at one followed two-wheeler, in time order, for the human check. One row or two, whichever shows them larger."""

    def sheet(n: int, rows: int) -> Image.Image:
        best = sorted(sorted(looks, key=lambda q: -q.quality)[:n], key=lambda q: q.t)
        P = [vehicle_picture(q.im, q.vehicle) for q in best]
        h = max(p.height for p in P)
        P = [p.resize((max(1, round(p.width * h / p.height)), h), Image.LANCZOS) for p in P]
        each = -(-len(P) // rows)
        L = [P[k:k + each] for k in range(0, len(P), each)]
        out = Image.new("RGB", (max(sum(p.width + 8 for p in r) for r in L) - 8, len(L) * (h + 8) - 8), "#141c24")
        for y, r in enumerate(L):
            x = 0
            for p in r:
                out.paste(p, (x, y * (h + 8)))
                x += p.width + 8
        return out

    n = len(looks)
    return max([sheet(min(n, 3), 1)] + ([sheet(4, 2)] if n > 3 else [sheet(2, 2)] if n > 1 else []),
               key=lambda q: (q.height + 8) / (1 if q.height <= 370 else 2) / max(q.size))


def mark(im: Image.Image, vehicles, size: float = 1.0, words_from: float = 0) -> Image.Image:
    """Draw what the computer saw on each ridden two-wheeler. Blue = helmet, orange = no helmet, grey = cannot tell.
    words_from: riders lower than this many pixels get the coloured box only, so far-away labels do not pile up."""
    from .vision import NO_HELMET_LINE

    im, k = im.copy(), max(im.width / 1920, .5) * size
    d, font = ImageDraw.Draw(im), ImageFont.load_default(size=22 * k)
    for v in vehicles:  # no number plate is ever shown
        x, y, w, h = v.box
        _hide(im, (x + .1 * w, y + .6 * h, x + .9 * w, y + h))
    for v in sorted(vehicles, key=lambda v: v.box[1] + v.box[3]):
        p, (x, y, w, h) = v.says, v.box
        if not p or p["ridden"] < .5:  # not judged yet, or nobody on it
            continue
        two, tags = p["two"] >= .5, []
        for who, a in (("driver", "driver"), ("passenger", "behind"))[:2 if two else 1]:
            clear, bare = p["read_" + a] >= .5, p["no_" + a] > NO_HELMET_LINE
            word, col = ("can't tell", "#6b7780") if not clear else ("no helmet", "#c2410c") if bare else ("helmet", "#1f5fa8")
            tags.append((f"{who}: {word}" if two else word, col))
        d.rounded_rectangle((x, y, x + w, y + h), 8 * k, outline="white", width=round(5 * k))
        d.rounded_rectangle((x + k, y + k, x + w - k, y + h - k), 8 * k, outline=min(tags, key=lambda t: "no helmet" not in t[0])[1], width=round(3 * k))
        Y = max(2, y - len(tags) * 34 * k)
        for t, col in tags if h >= words_from else []:
            a = d.textbbox((0, 0), t, font=font)
            X = min(max(4, x + w / 2 - a[2] / 2 - 6 * k), im.width - a[2] - 14 * k)
            d.rounded_rectangle((X, Y, X + a[2] + 12 * k, Y + a[3] + 8 * k), 5 * k, fill=col)
            d.text((X + 6 * k, Y + 2 * k), t, fill="white", font=font)
            Y += 34 * k
    return im


GROUP = 10.0  # seconds. Riders who pass within the same ten seconds are alike, so they are one piece of evidence


def count(files: list[Path], pictures: Path, prefix: str, say=print, eye=None) -> Counted:
    """Pictures: every two-wheeler in each one. Videos: every two-wheeler is followed and counted once."""
    from .vision import Analyser, ai_count, to_json

    eye, out, n, broken = eye or Analyser(), Counted(), 0, 0
    pictures.mkdir(parents=True, exist_ok=True)

    def add(group, picture, ai, **more):
        uid = f"{prefix}-{len(out.units):05d}"
        picture.save(pictures / f"{uid}.jpg", quality=82)
        out.units.append(dict(id=uid, frame=group, img=f"{uid}.jpg", human=None,
                              ai={r: [round(float(t), 4) for t in ai(r)] for r in ("driver", "passenger")}, **more))

    for f in files:
        if f.suffix.lower() not in PICTURES:
            continue
        try:
            im = Image.open(f).convert("RGB")
        except (OSError, Image.DecompressionBombError):  # one broken picture must not lose the rest of the count
            broken += 1
            say(f"{broken} {'picture' if broken == 1 else 'pictures'} could not be opened, left out")
            continue
        n += 1
        out.dark.append(is_dark(im))
        vs = eye(im)
        for v in vs:
            add(f.stem, vehicle_picture(im, v), lambda r: ai_count(v, r), seen=to_json(v))
        say(f"{n} pictures read, {len(out.units)} two-wheelers found")
    for f in files:
        if f.suffix.lower() in VIDEOS:
            _video(f, eye, add, out, say)
    return out


def _video(f: Path, eye, add, out: Counted, say) -> None:
    from .riders import count_of, people, together
    from .track import RATE, best_looks, facts, follow, passing, real

    seconds, waiting, told = [0.0], [], [0.0]

    def tick(t):
        seconds[0] = t + 1 / RATE
        if t - told[0] >= 10:
            told[0] = t
            say(f"{t / 60:.1f} minutes of video watched, {len(out.units)} two-wheelers counted")

    def judge():
        looks = [best_looks(k) for k in waiting]
        z, at = eye.riders([(q.im, q.vehicle.box) for L in looks for q in L]), 0
        for k, L in zip(waiting, looks):
            p, at, t = together(z[at:at + len(L)], eye.riders.fit), at + len(L), k.times[-1]
            p["ridden"] = passing(p["ridden"], facts(k))
            add(f"{f.stem}-{int(t // GROUP) * int(GROUP)}s", rider_strip(L), lambda r: count_of(p, r),
                seen={a: round(b, 4) for a, b in p.items()}, time=round(t, 1), riders=round(people(p), 3))
        waiting.clear()

    for k in follow(f, _Light(eye.find, out.dark), say=tick):
        if real(k):
            waiting.append(k)
        if len(waiting) >= 12:
            judge()
    if waiting:
        judge()
    out.minutes += seconds[0] / 60
    say(f"{out.minutes:.1f} minutes of video watched, {len(out.units)} two-wheelers counted")
