"""Streets for the map. Fetched once from OpenStreetMap for the area around your places, then kept in the project folder, so the map works offline."""
from __future__ import annotations

import json
import math
import re
import urllib.parse
import urllib.request

SERVERS = ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter")
KINDS = dict(motorway=3, trunk=3, primary=3, secondary=2, tertiary=2, unclassified=1, residential=1)  # how wide it is drawn
SHAPE = 1.25  # the map is this much wider than high
CREDIT = "Streets: OpenStreetMap contributors, ODbL."


def read_spot(text: str) -> tuple[float, float]:
    """'12.9716, 77.5946' or a Google Maps link -> (latitude, longitude)."""
    m = re.search(r"!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)", text) or re.search(r"(-?\d{1,2}(?:\.\d+)?)\s*[,\s]\s*(-?\d{1,3}(?:\.\d+)?)", text)
    if not m or abs(float(m[1])) > 85 or abs(float(m[2])) > 180:
        raise ValueError("Give the spot as two numbers, such as 12.9716, 77.5946. In Google Maps, right-click the place to copy them.")
    return round(float(m[1]), 6), round(float(m[2]), 6)


def area(spots: list[tuple[float, float]]) -> list[float]:
    """South, west, north, east around the places, with room at the edges, in the shape of the map."""
    la, lo = [s[0] for s in spots], [s[1] for s in spots]
    mid, k = (min(la) + max(la)) / 2, math.cos(math.radians(sum(la) / len(la)))
    high = max((max(la) - min(la)) * 1.7, (max(lo) - min(lo)) * k * 1.5 / SHAPE, .009)  # at least about 1 km high
    if high > .3:
        raise ValueError("These places are too far apart for one street map (more than about 30 km).")
    wide, c = high * SHAPE / k, (min(lo) + max(lo)) / 2
    return [round(v, 6) for v in (mid - high / 2, c - wide / 2, mid + high / 2, c + wide / 2)]


def fetch(box: list[float]) -> dict:
    """Only the corners of the area are sent."""
    big = box[2] - box[0] > .06  # small streets would fill a large map with ink
    kinds = "|".join(k for k, w in KINDS.items() if w > 1 or not big)
    b = ",".join(str(v) for v in box)
    q = (f'[out:json][timeout:50];(way["highway"~"^({kinds})$"]({b});way["leisure"="park"]({b});way["natural"="water"]({b}););out geom;')
    for url in (SERVERS[0], *SERVERS):  # the main server is often busy for a moment, so it gets a second try
        try:
            r = urllib.request.Request(url, urllib.parse.urlencode(dict(data=q)).encode(), {"User-Agent": "street-map-fetch/1.0"})
            with urllib.request.urlopen(r, timeout=60) as f:
                return shape(json.load(f), box)
        except (OSError, ValueError):
            continue
    raise ValueError("The street map could not be fetched. Check the internet connection and try again. The places are saved.")


def shape(found: dict, box: list[float]) -> dict:
    """Lines as whole numbers: hundred-thousandths of a degree from the south-west corner."""
    out = dict(box=box, roads={"1": [], "2": [], "3": []}, parks=[], water=[], credit=CREDIT)
    for w in found.get("elements", []):
        line, t = [], w.get("tags", {})
        for p in w.get("geometry") or []:
            q = [round((p["lon"] - box[1]) * 1e5), round((p["lat"] - box[0]) * 1e5)]
            if not line or abs(q[0] - line[-1][0]) + abs(q[1] - line[-1][1]) > 3:
                line.append(q)
        flat = [v for q in line for v in q]
        if len(line) < 2:
            continue
        if t.get("highway") in KINDS:
            out["roads"][str(KINDS[t["highway"]])].append(flat)
        elif t.get("leisure") == "park":
            out["parks"].append(flat)
        elif t.get("natural") == "water":
            out["water"].append(flat)
    if not any(out["roads"].values()):
        raise ValueError("No streets found around these places. Check the numbers.")
    return out
