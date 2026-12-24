"""The sums behind Find, Act and Prove. Plain NumPy, no models.

A survey is a list of units (one unit = one two-wheeler). Each unit has:
  frame   the picture it came from (riders in one picture are alike, so pictures are the independent pieces)
  ai      (people counted, people without a helmet) from the computer
  human   the same pair from a person, or None if nobody checked that unit

The estimate uses every computer count, then shifts it by the average computer mistake seen in the checked units.
This is a double-sampling regression estimator (also called prediction-powered inference).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from math import lgamma, log
from statistics import NormalDist

import numpy as np

Z = NormalDist()
RISK_CUT = 0.42  # a helmet lowers a rider's risk of dying in a crash by about 42% (Cochrane review, Liu 2008)


@dataclass
class Rate:
    rate: float  # share wearing a helmet, 0 to 1
    low: float
    high: float
    se: float
    people: int  # people counted
    vehicles: int
    frames: int
    checked: int  # vehicles a person checked
    method: str  # "checked", "computer only" or "hand count"
    se_all: float | None = None  # what the error would be if a person had checked every vehicle: only more pictures can beat this

    def dict(self):  # "nobody counted" gives no number, not a broken one
        return {k: None if isinstance(v, float) and not np.isfinite(v) else v for k, v in asdict(self).items()}


def _t(df: float, level: float) -> float:
    """Student t cut-off (Cornish-Fisher expansion; close enough for df >= 4)."""
    z = Z.inv_cdf(.5 + level / 2)
    if not np.isfinite(df) or df > 200:
        return z
    df = max(df, 4)
    g = (z**3 + z) / 4, (5 * z**5 + 16 * z**3 + 3 * z) / 96, (3 * z**7 + 19 * z**5 + 17 * z**3 - 15 * z) / 384
    return z + g[0] / df + g[1] / df**2 + g[2] / df**3


def _range(p: float, se: float, df: float, level: float) -> tuple[float, float]:
    """Error range on the logit scale, so it never leaves 0 to 1."""
    q = min(max(p, .005), .995)
    h = _t(df, level) * se / (q * (1 - q))
    a = np.log(q / (1 - q))
    f = lambda v: float(1 / (1 + np.exp(-np.clip(v, -30, 30))))
    return min(f(a - h), p), max(f(a + h), p)


def _cluster_var(psi: np.ndarray, frame: np.ndarray) -> tuple[float, int]:
    _, idx = np.unique(frame, return_inverse=True)
    s = np.bincount(idx, weights=psi)
    G = len(s)
    return (float((s**2).sum() * G / (G - 1)) if G > 1 else float("inf")), G


def _floor(R: float, people: float) -> float:
    """Riders counted as if each were independent. No range may be tighter than this, however alike the pictures look."""
    q = (R * people + 2) / (people + 4)
    return q * (1 - q) / people


MIN_MOMENTS = 5  # with fewer separate moments, the riders are too alike to say how sure the answer is
MIN_CHECKS = 30  # with fewer, a handful of odd vehicles would move the rate more than the computer is wrong
COMPUTER_ERROR = .07  # typical error of the computer alone, over the 8 video places and 3 Indian tests (docs/RESULTS.md)
CLEAR_CASES = .5  # how often a clear case is picked for checking, against an average one


def check_weights(ai) -> np.ndarray:
    """How often each unit should be picked for the human check. Unsure ones more often, but every one has a chance.

    The computer says "a people, b without a helmet" as chances. The weight is how far the truth could be from that.
    """
    a, b = np.asarray(ai, float).reshape(-1, 2).T
    R = b.sum() / max(a.sum(), 1e-9)
    v = b * (1 - R) ** 2 + (a - b) * R**2 - (b - R * a) ** 2
    w = np.sqrt(np.clip(v, 0, None))
    return np.ones(len(w)) if w.sum() < 1e-9 else np.maximum(w / w.mean(), CLEAR_CASES)


def who_to_check(ai) -> np.ndarray:
    """The newer picking rule, used for new counts: vehicles with riders on them, and unsure ones, come up more often.

    check_weights trusts the computer too much on clear cases, where its rare mistakes are big. This rule was chosen on
    used-up test data (research/36_picking_rule.py).
    """
    a, b = np.asarray(ai, float).reshape(-1, 2).T
    R = b.sum() / max(a.sum(), 1e-9)
    v = np.clip(b * (1 - R) ** 2 + (a - b) * R**2 - (b - R * a) ** 2, 0, None)
    return np.sqrt(.01 + .6 * v + .06 * np.clip(a, 0, 1.5))


def _picked(w: np.ndarray, m: int) -> np.ndarray:
    """Chance that each unit is among the m picked, when they are picked in proportion to w."""
    p, sure = np.ones(len(w)), np.zeros(len(w), bool)
    while m - sure.sum() > 0 and (~sure).any():
        p[~sure] = (m - sure.sum()) * w[~sure] / w[~sure].sum()
        if not (new := ~sure & (p >= 1)).any():
            break
        p[new] = 1.0
        sure |= new
    return np.clip(p, 1e-6, 1)


def wearing_rate(frame, ai, human=None, level: float = .95, computer_error: float = COMPUTER_ERROR, weights=None) -> Rate:
    """Helmet-wearing rate with an error range.

    frame: one label per unit. ai: n x 2 array or None for a pure hand count. human: list of pairs or None.
    computer_error: extra margin (one standard error) added when nobody has checked the computer.
    weights: from check_weights, if the checked units were picked that way. None means all were equally likely.
    """
    frame = np.asarray(frame)
    n = len(frame)
    human = [None] * n if human is None else list(human)
    seen = np.array([h is not None for h in human], bool)
    H = np.array([h if h is not None else (0, 0) for h in human], float).reshape(n, 2)
    f = np.zeros((n, 2)) if ai is None else np.asarray(ai, float).reshape(n, 2)
    m = int(seen.sum())

    def out(p_no, se, df, people, method, se_all=None):
        p = float(np.clip(1 - p_no, 0, 1))
        lo, hi = _range(p, se, df, level)
        return Rate(p, lo, hi, float(se), int(round(people)), n, len(np.unique(frame)), m, method, se_all)

    if ai is None:  # pure hand count: only units somebody counted
        T = H[seen, 0].sum()
        if T == 0:
            return Rate(float("nan"), 0, 1, float("inf"), 0, n, len(np.unique(frame)), m, "hand count")
        R = H[seen, 1].sum() / T
        v, G = _cluster_var((H[seen, 1] - R * H[seen, 0]) / T, frame[seen])
        return out(R, max(v, _floor(R, T)) ** .5, G - 1, T, "hand count")

    T = f[:, 0].sum()
    if T == 0:
        return Rate(float("nan"), 0, 1, float("inf"), 0, n, len(np.unique(frame)), m, "computer only")
    if m < MIN_CHECKS or H[seen, 0].sum() == 0 or len(np.unique(frame[seen])) < MIN_MOMENTS:  # too few checks to correct anything
        R = f[:, 1].sum() / T
        v, G = _cluster_var((f[:, 1] - R * f[:, 0]) / T, frame)
        return out(R, (max(v, _floor(R, T)) + computer_error**2) ** .5, G - 1, T, "computer only")

    # start from the hand-checked part, then let the computer's counts sharpen it
    k = 1 / _picked(np.ones(n) if weights is None else np.asarray(weights, float), m)[seen]  # each check stands for k units
    K = k.sum()
    R = (k @ H[seen, 1]) / (k @ H[seen, 0])
    for _ in range(3):
        u, g = (H[:, 1] - R * H[:, 0])[seen], (f[:, 1] - R * f[:, 0])[seen]
        du, dg = u - k @ u / K, g - k @ g / K
        lam = float(np.clip((k * du) @ dg / ((k * dg) @ dg), 0, 1)) if (k * dg) @ dg > 1e-9 else 0.0
        no = lam * f[:, 1].mean() + k @ (H[seen, 1] - lam * f[seen, 1]) / K
        al = lam * f[:, 0].mean() + k @ (H[seen, 0] - lam * f[seen, 0]) / K
        R = float(np.clip(no / max(al, 1e-9), 0, 1))
    u, g = H[:, 1] - R * H[:, 0], f[:, 1] - R * f[:, 0]
    psi = lam * (g - g.mean()) / n
    e = u[seen] - lam * g[seen]
    psi[seen] += k * (e - k @ e / K) / K
    v, _ = _cluster_var(psi / al, frame)
    if R <= 0 or R >= 1 or v == 0:
        v = max(v, .25 / (m + 4) / m)
    d = k * (e - k @ e / K) / K / al
    by_checks = float((d**2 * (1 - 1 / k)).sum())  # the part of the doubt that more checking would remove
    return out(R, v**.5, len(np.unique(frame[seen])) - 1, T, "checked", float(max(v - by_checks, _floor(R, T)) ** .5))


# ---------------------------------------------------------------- Prove

def compare(before: Rate, after: Rate, others: list[tuple[Rate, Rate]] = (), level: float = .95) -> dict:
    """Did helmet use really change? `others` are places with no drive, counted at the same two times."""
    d, v = after.rate - before.rate, before.se**2 + after.se**2
    drift = drift_v = 0.0
    if others:
        ds = np.array([b.rate - a.rate for a, b in others])
        drift = float(ds.mean())
        drift_v = sum(a.se**2 + b.se**2 for a, b in others) / len(others) ** 2
    net, se = d - drift, (v + drift_v) ** .5
    z = Z.inv_cdf(.5 + level / 2)
    lo, hi = net - z * se, net + z * se
    full = lambda r: r.se if r.se_all is None else min(r.se, r.se_all)
    se_all = (full(before)**2 + full(after)**2 + (sum(full(a)**2 + full(b)**2 for a, b in others) / len(others)**2 if others else 0)) ** .5
    word = "rose" if lo > 0 else "fell" if hi < 0 else "too small to tell"
    unsure = before.method == "computer only" or after.method == "computer only"
    risk = lambda p: 1 - RISK_CUT * p
    lower = lambda c: 1 - risk(min(max(before.rate + c, 0), 1)) / risk(before.rate)
    return dict(change=d, drift=drift, net=net, low=lo, high=hi, se=se, verdict=word, others=len(others),
                needs_check=unsure, smallest_seen=(z + Z.inv_cdf(.8)) * se,
                smallest_if_all_checked=float((z + Z.inv_cdf(.8)) * se_all),
                deaths_cut=lower(net), deaths_cut_low=lower(lo), deaths_cut_high=lower(hi))


def riders_needed(rate: float, change: float, power: float = .8, level: float = .95, alike: float = 1.7,
                  comparison: bool = False, skill: float = 0.0, counted: int = 0) -> dict:
    """How many riders to check in each round (before, and again after) to notice a given change.

    alike: how much riders in one picture resemble each other (1 = not at all). 1.7 was measured on real clips,
    one place at a time, over 8 places (research/36_picking_rule.py).
    skill: how closely the computer agrees with people, 0 to 1 (a correlation). counted: riders the computer counts.
    """
    p2 = min(max(rate + change, .01), .99)
    v = (rate * (1 - rate) + p2 * (1 - p2)) * (2 if comparison else 1) * alike
    want = (change / (Z.inv_cdf(.5 + level / 2) + Z.inv_cdf(power))) ** 2
    alone = v / want
    left = want - v * skill**2 / max(counted, 1) if counted else 0
    helped = v * (1 - skill**2) / left if counted and left > 0 else alone
    return dict(by_hand=int(np.ceil(alone)), with_computer=int(np.ceil(min(alone, helped))))


# ---------------------------------------------------------------- Act

DEATH_YEARS = 3  # deaths are asked for the last three years, as India does for accident black spots


def deaths_a_year(places: list[dict], share: np.ndarray, rng) -> np.ndarray:
    """Likely rider deaths a year at each place (rows are draws), from its own record and its traffic.

    A few deaths at one place are partly luck. So each record is pulled towards what its traffic would suggest: more traffic and
    fewer helmets mean more deaths. How far depends on how much the places really differ (empirical Bayes, the usual way to rank
    accident spots). A place with no record gets what its traffic suggests, with a wide range.
    """
    seen = np.array([p.get("deaths") is not None for p in places])
    d = np.array([p.get("deaths") or 0 for p in places], float)
    risk = np.array([p["flow"] for p in places]) * (1 - RISK_CUT * np.array([p["rate"].rate for p in places]))
    usual = np.maximum(risk * (d.sum() + .5) / risk[seen].sum(), 1e-9)  # deaths in the whole period, if only traffic and helmets mattered
    ks = np.array([.5, 1, 2, 4, 8])  # small: places differ a lot. large: hardly
    fit = np.array([sum(lgamma(k + n) - lgamma(k) + k * log(k / (k + m)) + n * log(m / (k + m)) for n, m in zip(d[seen], usual[seen])) for k in ks])
    k = rng.choice(ks, size=(len(share), 1), p=np.exp(fit - fit.max()) / np.exp(fit - fit.max()).sum())
    return rng.gamma(k + d * seen) / (k / usual + seen) / DEATH_YEARS


def plan(places: list[dict], drives: int = 2, draws: int = 4000, seed: int = 0) -> list[dict]:
    """Rank places for the next drive.

    Each place: name, rate (Rate), flow (riders an hour), optional deaths (riders killed there in the last three years).
    Need = riders without a helmet passing each hour. If deaths are known for any place, need = rider deaths in ten years
    that would not happen if everyone there wore a helmet. The error range of every rate is carried through, so each place
    gets the chance that it truly belongs in the top `drives`.
    """
    rng = np.random.default_rng(seed)
    n = len(places)
    drives = min(drives, n)
    S = np.zeros((draws, n))
    for j, p in enumerate(places):
        r = p["rate"]
        q = min(max(r.rate, .005), .995)
        se = min(r.se, .5) / (q * (1 - q))
        x = np.log(q / (1 - q)) + se * rng.standard_normal(draws)
        S[:, j] = 1 - 1 / (1 + np.exp(-x))
    if any(p.get("deaths") for p in places):
        S = 10 * deaths_a_year(places, S, rng) * RISK_CUT * S / (1 - RISK_CUT * (1 - S))
        need = S.mean(0)
    else:
        S = S * np.array([p["flow"] for p in places])
        need = np.array([(1 - p["rate"].rate) * p["flow"] for p in places])
    top = np.argsort(-S, axis=1)[:, :drives]
    chance = np.array([(top == j).any(1).mean() for j in range(n)])
    order = np.argsort(-need)
    out = []
    for rank, j in enumerate(order):
        p, c = places[j], float(chance[j])
        if rank < drives:
            advice = "drive here next" if c >= .6 else "count more first"
        else:
            advice = "count more first" if c >= .4 else "wait"
        out.append(dict(name=p["name"], rank=rank + 1, no_helmet_per_hour=(1 - p["rate"].rate) * p["flow"],
                        need=float(need[j]), low=float(np.percentile(S[:, j], 2.5)),
                        high=float(np.percentile(S[:, j], 97.5)), chance=c, advice=advice, compare_with=None))
    # a comparison place: no drive there, most similar wearing rate and traffic
    by = {p["name"]: p for p in places}
    free = [o for o in out if o["advice"] == "wait"]
    for o in out:
        if o["advice"] == "drive here next" and free:
            a = by[o["name"]]
            best = min(free, key=lambda q: abs(by[q["name"]]["rate"].rate - a["rate"].rate)
                       + .2 * abs(np.log(by[q["name"]]["flow"] / a["flow"])))
            o["compare_with"] = best["name"]
    return out
