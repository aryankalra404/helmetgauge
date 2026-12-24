"""A project on disk: places, surveys, human checks and drives, in one readable JSON file plus small pictures.

A survey is one count at one place on one day. It is either
  camera  the computer read pictures; people check a random part of the vehicles
  hand    someone stood at the road and tallied (tools/tally.html)
"""
from __future__ import annotations

import csv
import io
import json
import os
import math
import random
import re
import threading
from datetime import date
from pathlib import Path

import numpy as np

from . import streets
from .stats import MIN_MOMENTS, Rate, check_weights, compare, plan, riders_needed, wearing_rate, who_to_check

ROLES = ("all", "driver", "passenger")
LABEL = re.compile(r"^(-|[HNU]{1,3})$")  # one letter per person, driver first: Helmet, No helmet, Unclear. "-" = nobody
LIST_HEAD = ["place", "spot", "riders_killed", "why"]
CSV_HEAD = ["place", "minute", "driver_helmet", "driver_none", "passenger_helmet", "passenger_none"]


MIN_PEOPLE = 30  # a smaller count is kept, but never used in place of a bigger one
MIN_MINUTES = 5  # shorter counts say too little about how many riders pass in an hour
ROUGH_MINUTES = 1  # good enough when nobody has even guessed the traffic


def label_counts(label: str, role: str) -> tuple[int, int]:
    """(people seen clearly, people without a helmet)"""
    who = "" if label == "-" else label if role == "all" else label[:1] if role == "driver" else label[1:]
    return who.count("H") + who.count("N"), who.count("N")


def _pair(c: dict, role: str) -> tuple[float, float]:
    if role != "all":
        return tuple(c[role])
    return c["driver"][0] + c["passenger"][0], c["driver"][1] + c["passenger"][1]


def survey_rate(s: dict, role: str = "all") -> Rate:
    U = s["units"]
    if s["kind"] == "hand":
        return wearing_rate([u["frame"] for u in U], None, [_pair(u["count"], role) for u in U])
    human = [None if u.get("human") is None else label_counts(u["human"], role) for u in U]
    return wearing_rate([u["frame"] for u in U], [_pair(u["ai"], role) for u in U], human, weights=pick_weights(s))


PICK_RULES = {"unsure more often": check_weights, "riders and unsure more often": who_to_check}  # none given: all alike


def pick_weights(s: dict) -> np.ndarray | None:
    """How often each vehicle comes up for checking. A count keeps the rule it started with, or its sums would be wrong."""
    rule = PICK_RULES.get(s.get("pick"))
    return rule([_pair(u["ai"], "all") for u in s["units"]]) if rule and s["units"] else None


def _on_road(u: dict) -> float:
    """1 for a two-wheeler with a rider, less when it may be a parked bike. A person's answer settles it."""
    if u.get("human") is not None:
        return float(u["human"] != "-")
    return u.get("seen", {}).get("ridden", 1.0)


def _slug(name: str, taken) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40] or "item"
    out, k = base, 2
    while out in taken:
        out, k = f"{base}-{k}", k + 1
    return out


def in_the_dark(s: dict) -> bool:
    return s.get("dark", 0) >= .3


class Project:
    def __init__(self, folder: Path | str):
        self.dir = Path(folder)
        self.file = self.dir / "project.json"
        self.lock = threading.RLock()
        self.d = json.loads(self.file.read_text()) if self.file.exists() else dict(
            name=self.dir.name, note="", places=[], surveys=[], drives=[])
        self._memo: dict = {}

    def save(self) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        tmp = self.file.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.d, indent=1))
        os.replace(tmp, self.file)

    # ---- reading

    def place(self, pid: str) -> dict:
        return next(p for p in self.d["places"] if p["id"] == pid)

    def survey(self, sid: str) -> dict:
        return next(s for s in self.d["surveys"] if s["id"] == sid)

    def surveys(self, pid: str) -> list[dict]:
        return sorted((s for s in self.d["surveys"] if s["place"] == pid), key=lambda s: s["date"])

    def rate(self, s: dict, role: str = "all") -> Rate:
        key = (s["id"], role, sum(u.get("human") is not None for u in s["units"]),
               "".join(u.get("human") or "." for u in s["units"]))
        if key not in self._memo:
            self._memo[key] = survey_rate(s, role)
        return self._memo[key]

    def small(self, s: dict) -> bool:
        return self.rate(s).people < MIN_PEOPLE

    def short(self, s: dict) -> bool:
        """Too few separate moments (or pictures) for checks to correct the count, however many riders are checked."""
        return s["kind"] == "camera" and len({u["frame"] for u in s["units"]}) < MIN_MOMENTS

    def unsaid(self, p: dict) -> bool:
        """Nobody has said how many riders pass here, and no video shows it."""
        return bool(self.flow(p).get("unknown", p.get("unknown")))

    def newest(self, S: list[dict]) -> dict | None:
        """The newest count that is big enough, or the newest one if all are small."""
        return next((s for s in reversed(S) if not self.small(s)), S[-1] if S else None)

    def flow(self, p: dict) -> dict:
        """Riders passing in an hour: measured by the newest long enough video or hand count, or else the typed guess.
        If nobody typed one, a video of a minute or more gives a rough number (measured stays 0)."""
        for s in reversed(self.surveys(p["id"])):
            if s.get("minutes", 0) >= (ROUGH_MINUTES if p.get("unknown") else MIN_MINUTES):
                n = sum(u["riders"] if "riders" in u else sum(u["count"][r][0] for r in ("driver", "passenger")) if "count" in u else 0
                        for u in s["units"])
                if n:
                    long = s["minutes"] >= MIN_MINUTES
                    return dict(flow=max(round(n * s.get("every", 1) / s["minutes"] * 60), 1), unknown=False, measured=s["minutes"] if long else 0, rough=0 if long else s["minutes"])
        return dict(flow=p["flow"], measured=0)

    def next_unit(self, s: dict) -> dict | None:
        """Vehicles are checked in a fixed random order, unsure ones more often near the front.

        The sums know how likely each vehicle was to be picked, so stopping early still gives a fair answer.
        """
        r, w = random.Random(s["id"]), pick_weights(s)
        turn = [-math.log(1 - r.random()) / (1 if w is None else w[i]) for i in range(len(s["units"]))]
        order = sorted(range(len(turn)), key=turn.__getitem__)
        return next((s["units"][i] for i in order if s["units"][i].get("human") is None), None)

    # ---- changing

    def add_place(self, name: str, flow: float | None, deaths: int | None = None) -> dict:
        with self.lock:
            p = dict(id=_slug(name, {p["id"] for p in self.d["places"]}), name=name.strip()[:80],
                     flow=max(float(flow or 100), 1), deaths=_deaths(deaths))
            if not flow:
                p["unknown"] = True  # nobody has said how many riders pass here
            self.d["places"].append(p)
            self.save()
            return p

    def change_place(self, pid: str, name: str, flow: float | None, deaths: int | None = None) -> None:
        if not name.strip():
            raise ValueError("Give the place a name.")
        if flow is not None and not flow >= 1:
            raise ValueError("Riders in an hour must be 1 or more.")
        with self.lock:
            p = self.place(pid)
            p.update(name=name.strip()[:80], deaths=_deaths(deaths))
            if flow is not None:  # None: still not known, so nothing changes
                p["flow"] = float(flow)
                p.pop("unknown", None)
            self.save()

    def remove_place(self, pid: str) -> None:
        """Take out a place with its counts and drives."""
        with self.lock:
            self.place(pid)
            for s in self.surveys(pid):
                self.remove_survey(s["id"])
            self.d["places"] = [p for p in self.d["places"] if p["id"] != pid]
            self.d["drives"] = [d | dict(others=[o for o in d["others"] if o != pid]) for d in self.d["drives"] if d["place"] != pid]
            self.save()

    def remove_survey(self, sid: str) -> None:
        with self.lock:
            gone = self.survey(sid)
            self.d["surveys"] = [s for s in self.d["surveys"] if s["id"] != sid]
            self.save()
            used = {u.get("img") for s in self.d["surveys"] for u in s["units"]}
            for u in gone["units"]:
                if u.get("img") and u["img"] not in used:
                    (self.dir / "pictures" / Path(u["img"]).name).unlink(missing_ok=True)

    def remove_drive(self, place: str, day: str) -> None:
        with self.lock:
            self.d["drives"] = [d for d in self.d["drives"] if (d["place"], d["date"]) != (place, day)]
            self.save()

    def put_spots(self, spots: dict[str, str]) -> None:
        """Save where the places are."""
        read = {pid: streets.read_spot(t) if t.strip() else None for pid, t in spots.items()}
        with self.lock:
            for pid, at in read.items():
                self.place(pid)["spot"] = at
            self.save()

    def save_streets(self) -> None:
        """Keep the streets around the places in the project folder, so the map also works there without internet."""
        known = [p["spot"] for p in self.d["places"] if p.get("spot")]
        if known and not self.streets_fit():
            text = json.dumps(streets.fetch(streets.area(known)), separators=(",", ":"))
            (self.dir / "streets.json").write_text(text)

    def streets_fit(self) -> bool:
        """Is there a street map, and are all places on it?"""
        f, known = self.dir / "streets.json", [p["spot"] for p in self.d["places"] if p.get("spot")]
        if not f.is_file() or not known:
            return False
        s, w, n, e = json.loads(f.read_text())["box"]
        return all(s < a < n and w < b < e for a, b in known)

    def add_survey(self, place: str, day: str, kind: str, units: list[dict], minutes: float = 0.0, dark: float = 0.0) -> dict:
        self.place(place)
        date.fromisoformat(day)
        with self.lock:
            s = dict(id=_slug(f"{place}-{day}", {s["id"] for s in self.d["surveys"]}), place=place, date=day,
                     kind=kind, units=units, own=True)  # own: not one of the example's pictures
            if kind == "camera":
                s["pick"] = "riders and unsure more often"
            if minutes:
                s["minutes"] = round(float(minutes), 2)
            if dark:
                s["dark"] = round(float(dark), 2)  # share of its pictures taken at night, or close to it
            self.d["surveys"].append(s)
            self.save()
            return s

    def add_drive(self, place: str, day: str, others: list[str] = ()) -> dict:
        self.place(place)
        date.fromisoformat(day)
        with self.lock:
            d = dict(place=place, date=day, others=[self.place(o)["id"] for o in others if o != place])
            self.d["drives"] = [x for x in self.d["drives"] if (x["place"], x["date"]) != (place, day)] + [d]
            self.save()
            return d

    def check(self, sid: str, uid: str, label: str | None) -> None:
        if label is not None and not LABEL.match(label):
            raise ValueError("A label is one letter per person: H, N or U. Use - for nobody.")
        with self.lock:
            u = next(u for u in self.survey(sid)["units"] if u["id"] == uid)
            u["human"] = label
            self.save()

    def import_tally(self, text: str, day: str) -> list[dict]:
        """Read the CSV made by tools/tally.html. New places are added; set their traffic later."""
        rows = list(csv.DictReader(io.StringIO(text.strip().lstrip("\ufeff"))))
        if not rows or any(h not in rows[0] for h in CSV_HEAD):
            raise ValueError("The first line must be: " + ",".join(CSV_HEAD))
        by: dict[str, list[dict]] = {}
        for k, r in enumerate(rows):
            try:
                a, b, c, d = (int(r[h] or 0) for h in CSV_HEAD[2:])
            except ValueError:
                raise ValueError(f"Line {k + 2} has something that is not a whole number.") from None
            if (r.get("every") or "1") not in ("1", "2"):
                raise ValueError(f"Line {k + 2}: every must be 1 or 2.")
            if min(a, b, c, d) < 0:
                raise ValueError(f"Line {k + 2} has a number below zero.")
            if not (r["place"] or "").strip():
                raise ValueError(f"Line {k + 2} has no place name.")
            by.setdefault(r["place"].strip(), []).append(dict(
                id=f"m{k}", frame=str(r["minute"]), every=int(r.get("every") or 1), count=dict(driver=[a + b, b], passenger=[c + d, d])))
        for name, units in by.items():
            same = [s for p in self.d["places"] if p["name"].lower() == name.lower() for s in self.surveys(p["id"]) if s["kind"] == "hand" and s["date"] == day]
            if any([u["count"] for u in s["units"]] == [u["count"] for u in units] for s in same):
                raise ValueError(f"This count of {name} on that day was already added.")
        out = []
        for name, units in by.items():
            p = next((p for p in self.d["places"] if p["name"].lower() == name.lower()), None)
            riders = sum(u["count"]["driver"][0] + u["count"]["passenger"][0] for u in units)
            minutes, every = len({u["frame"] for u in units}), max(u.pop("every") for u in units)  # every: 2 when only every second one was counted
            hour = max(round(riders * every / max(minutes, 1) * 60), 1)
            p = p or self.add_place(name, hour)
            if p.pop("unknown", None):
                p["flow"] = hour
            s = self.add_survey(p["id"], day, "hand", units, minutes)
            if every > 1:
                s["every"] = every
                self.save()
            out.append(s)
        return out

    def import_list(self, text: str) -> dict:
        """Read a CSV of places to count, such as a police list of accident spots. Counts already here are not touched."""
        rows = list(csv.DictReader(io.StringIO(text.strip().lstrip("\ufeff"))))
        if not rows or "place" not in rows[0]:
            raise ValueError("The first line must name the columns: " + ",".join(LIST_HEAD) + ". Only place is needed.")
        ready = []
        for k, r in enumerate(rows):
            name, spot, killed = ((r.get(h) or "").strip() for h in ("place", "spot", "riders_killed"))
            if not name:
                raise ValueError(f"Line {k + 2} has no place name.")
            try:
                ready.append((name[:80], streets.read_spot(spot) if spot else None, _deaths(int(killed)) if killed else None, (r.get("why") or "").strip()[:300]))
            except ValueError as e:
                raise ValueError(f"Line {k + 2}: {e}") from None
        new = 0
        with self.lock:
            for name, spot, killed, why in ready:  # nothing is saved unless every line could be read
                p = next((p for p in self.d["places"] if p["name"].lower() == name.lower()), None)
                if not p:
                    p, new = self.add_place(name, None), new + 1
                p.update({k: v for k, v in dict(spot=spot, deaths=killed, why=why).items() if v not in (None, "")})
            self.save()
        return dict(new=new, known=len(ready) - new)

    # ---- the three answers

    def _brief(self, s: dict) -> dict:
        return dict(id=s["id"], place=s["place"], date=s["date"], kind=s["kind"], own=bool(s.get("own")), small=self.small(s), short=self.short(s), dark=in_the_dark(s),
                    vehicles=sum(u["count"]["driver"][0] for u in s["units"]) if s["kind"] == "hand" else round(sum(map(_on_road, s["units"]))),  # by hand: one driver each
                    checked=sum(u.get("human") is not None for u in s["units"]),
                    rates={r: self.rate(s, r).dict() for r in ROLES})

    def state(self, drives: int = 2) -> dict:
        places, ready = [], []
        for p in self.d["places"]:
            S = self.surveys(p["id"])
            places.append(p | self.flow(p) | dict(surveys=[self._brief(s) for s in S]))
            s = self.newest(S)
            if s and self.rate(s).people:
                ready.append(dict(name=p["id"], rate=self.rate(s), flow=self.flow(p)["flow"], deaths=p.get("deaths")))
        steps = plan(ready, drives) if ready else []
        for o in steps:
            s = self.newest(self.surveys(o["name"]))
            d, q = self.rate(s, "driver"), self.rate(s, "passenger")
            o["survey"] = s["id"]
            if o["advice"] == "drive here next" and self.rate(s).method == "computer only":
                o["advice"], o["compare_with"] = "film longer" if self.short(s) else "check first", None  # never send police out on an unchecked count
            elif self.unsaid(self.place(o["name"])):
                o["advice"], o["compare_with"] = "say traffic", None  # its rank rests on a number nobody gave
            o["focus"] = None  # only name a group when the gap is clearly bigger than its error
            if d.people and q.people and abs(d.rate - q.rate) > 1.96 * (d.se**2 + q.se**2) ** .5:
                o["focus"] = "passengers" if q.rate < d.rate else "drivers"
        return dict(name=self.d["name"], note=self.d.get("note", ""), example=bool(self.d.get("example")),
                    credit=self.d.get("credit", ""), on_map=self.streets_fit(), places=places, plan=steps, by_deaths=any(p["deaths"] for p in ready),
                    drives=[self.prove(d) for d in self.d["drives"]])

    def around(self, pid: str, day: str) -> tuple[dict | None, dict | None]:
        """The last good count up to the day of the drive, and the first good one after it."""
        S = self.surveys(pid)
        return self.newest([s for s in S if s["date"] <= day]), self.newest([s for s in S if s["date"] > day][::-1])

    def prove(self, d: dict, role: str = "all") -> dict:
        b, a = self.around(d["place"], d["date"])
        out = dict(d, name=self.place(d["place"])["name"], result=None, before=b and self._brief(b),
                   after=a and self._brief(a), other_rates=[])
        if not (a and b):
            return out
        pairs, name = [], out["name"]
        out["counts"] = [dict(name=name, survey=self._brief(b)), dict(name=name, survey=self._brief(a))]
        for o in d["others"]:
            ob, oa = self.around(o, d["date"])
            if ob and oa:
                pairs.append((self.rate(ob, role), self.rate(oa, role)))
                out["counts"] += [dict(name=self.place(o)["name"], survey=self._brief(s)) for s in (ob, oa)]
                out["other_rates"].append(dict(name=self.place(o)["name"], before=pairs[-1][0].dict(), after=pairs[-1][1].dict()))
        out["result"] = compare(self.rate(b, role), self.rate(a, role), pairs)
        return out


def _deaths(n) -> int | None:
    """Riders killed at a place in the last three years. None = nobody has looked it up, which is not the same as 0."""
    if n is None:
        return None
    if not 0 <= n <= 1000:
        raise ValueError("Riders killed must be a number from 0 to 1000.")
    return int(n)


AGREES = .72  # how closely the computer's count for one vehicle follows a person's (0.72 to 0.83 on used-up data, see data/picking_rule.json)
SPARE = 1.5  # checks to make for each rider needed: in many pictures no head can be read, or nobody is riding


def need(rate: float, change: float, comparison: bool = True) -> dict:
    """Riders to check in each count, by hand alone, or with the computer counting four times as many on video."""
    hand = riders_needed(rate, change, comparison=comparison)["by_hand"]
    m = riders_needed(rate, change, comparison=comparison, counted=4 * hand, skill=AGREES)["with_computer"]
    return dict(by_hand=hand, film=4 * hand, checks=math.ceil(SPARE * m))
