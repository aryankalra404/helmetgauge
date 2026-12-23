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
        out = Image.new("RGB", (max(sum(p.width + 8 for p in r) for r in L) - 8, len(L) * (h + 8) - 8), "white")
        for y, r in enumerate(L):
            x = 0
            for p in r:
                out.paste(p, (x, y * (h + 8)))
                x += p.width + 8
        return out

    n = len(looks)
    return max([sheet(min(n, 3), 1)] + ([sheet(4, 2)] if n > 3 else [sheet(2, 2)] if n > 1 else []),
               key=lambda q: (q.height + 8) / (1 if q.height <= 370 else 2) / max(q.size))


def mark(im: Image.Image, vehicles) -> Image.Image:
    """Draw what the computer saw: a ring on each head. Blue = helmet, orange = no helmet, grey = cannot tell."""
    from .vision import NO_HELMET_LINE

    im, k = im.copy(), max(im.width / 1920, .5)
    d, font = ImageDraw.Draw(im), ImageFont.load_default(size=22 * k)
    for v in vehicles:  # no number plate is ever shown
        x, y, w, h = v.box
        _hide(im, (x + .1 * w, y + .6 * h, x + .9 * w, y + h))
    for v in vehicles:
        if v.p_ridden < .5:
            continue
        two = len(v.people) > 1 and v.p_two >= .5
        for p in v.people:
            if not two and not p.main:
                continue
            role = p.role if two else "driver"
            clear = p.p_read >= .5
            word, col = ("can't tell", "#6b7780") if not clear else ("no helmet", "#c2410c") if (p.p_no_behind if two and p.role == "passenger" and p.p_no_behind is not None else p.p_no) > NO_HELMET_LINE else ("helmet", "#1f5fa8")
            x, y, r = p.head[0], p.head[1], .62 * p.head[2]
            r *= .85 if two else 1
            d.ellipse((x - r, y - r, x + r, y + r), outline="white", width=round(7 * k))
            d.ellipse((x - r + 2 * k, y - r + 2 * k, x + r - 2 * k, y + r - 2 * k), outline=col, width=round(4 * k))
            t = f"{role}: {word}" if two else word
            a = d.textbbox((0, 0), t, font=font)
            X = min(max(4, x - a[2] / 2 - 6 * k), im.width - a[2] - 14 * k)
            Y = max(2, y - r - a[3] - 14 * k)
            if two and p is max(v.people, key=lambda q: q.head[1]):  # the lower head gets its label underneath
                Y = min(im.height - a[3] - 10 * k, y + r + 6 * k)
            d.rounded_rectangle((X, Y, X + a[2] + 12 * k, Y + a[3] + 8 * k), 5 * k, fill=col)
            d.text((X + 6 * k, Y + 2 * k), t, fill="white", font=font)
    return im


GROUP = 10.0  # seconds. Riders who pass within the same ten seconds are alike, so they are one piece of evidence


def count(files: list[Path], pictures: Path, prefix: str, say=print, eye=None) -> Counted:
    """Pictures: every two-wheeler in each one. Videos: every two-wheeler is followed and counted once."""
    from .vision import Analyser, ai_count, to_json

    eye, out, n = eye or Analyser(), Counted(), 0
    pictures.mkdir(parents=True, exist_ok=True)

    def add(group, picture, ai, **more):
        uid = f"{prefix}-{len(out.units):05d}"
        picture.save(pictures / f"{uid}.jpg", quality=82)
        out.units.append(dict(id=uid, frame=group, img=f"{uid}.jpg", human=None,
                              ai={r: [round(float(t), 4) for t in ai(r)] for r in ("driver", "passenger")}, **more))

    for f in files:
        if f.suffix.lower() not in PICTURES:
            continue
        im = Image.open(f).convert("RGB")
        n += 1
        vs = eye(im)
        for v, j in zip(vs, to_json(vs)):
            add(f.stem, vehicle_picture(im, v), lambda r: ai_count(v, r), seen=j)
        say(f"{n} pictures read, {len(out.units)} two-wheelers found")
    for f in files:
        if f.suffix.lower() in VIDEOS:
            _video(f, eye, add, out, say)
    return out


def _video(f: Path, eye, add, out: Counted, say) -> None:
    from .track import RATE, best_looks, count_of, follow, real, together

    seconds, waiting, told = [0.0], [], [0.0]

    def tick(t):
        seconds[0] = t + 1 / RATE
        if t - told[0] >= 10:
            told[0] = t
            say(f"{t / 60:.1f} minutes of video watched, {len(out.units)} two-wheelers counted")

    def judge():
        looks = [best_looks(k) for k in waiting]
        eye.judge([(q.im, q.vehicle) for L in looks for q in L])
        for k, L in zip(waiting, looks):
            j = together([q.vehicle for q in L], k.moved)
            if j:
                t = k.times[-1]
                add(f"{f.stem}-{int(t // GROUP) * int(GROUP)}s", rider_strip(L), lambda r: count_of(j, r), seen=j,
                    time=round(t, 1), riders=round(j["p_ridden"] * (1 + j["p_two"]), 3))
        waiting.clear()

    for k in follow(f, eye.find, say=tick):
        if real(k):
            waiting.append(k)
        if len(waiting) >= 8:
            judge()
    if waiting:
        judge()
    out.minutes += seconds[0] / 60
    say(f"{out.minutes:.1f} minutes of video watched, {len(out.units)} two-wheelers counted")
