import numpy as np
import pytest
from helmetgauge.stats import Rate, check_weights, compare, plan, riders_needed, wearing_rate, who_to_check


def world(rng, rate, frames=60, sens=.75, spec=.93):
    """Made-up traffic with a known answer: riders come in pictures, the computer makes known mistakes."""
    frame, ai, hu = [], [], []
    a = rate * 12, (1 - rate) * 12
    for g in range(frames):
        p = rng.beta(*a)
        for _ in range(1 + rng.poisson(3)):
            k = 1 + (rng.random() < .2)
            no = rng.random(k) > p
            says = np.where(no, rng.random(k) < sens, rng.random(k) > spec)
            frame.append(g); hu.append((k, int(no.sum()))); ai.append((k, int(says.sum())))
    return np.array(frame), ai, hu


def check(rng, hu, m):
    keep = set(rng.choice(len(hu), min(m, len(hu)), replace=False).tolist())
    return [h if i in keep else None for i, h in enumerate(hu)]


def test_error_range_holds_and_check_removes_bias():
    for rate in (.55, .75, .9):
        rng, hit, est, raw = np.random.default_rng(1), 0, [], []
        for _ in range(400):
            f, ai, hu = world(rng, rate)
            r = wearing_rate(f, ai, check(rng, hu, 80))
            hit += r.low <= rate <= r.high
            est.append(r.rate); raw.append(1 - sum(a[1] for a in ai) / sum(a[0] for a in ai))
        assert .92 <= hit / 400 <= .985, (rate, hit / 400)
        assert abs(np.mean(est) - rate) < .01, (rate, np.mean(est), np.mean(raw))


def test_computer_makes_the_human_sample_go_further():
    rng, a, b = np.random.default_rng(2), [], []
    for _ in range(150):
        f, ai, hu = world(rng, .75, 80)
        c = check(rng, hu, 80)
        a.append(wearing_rate(f, ai, c).se); b.append(wearing_rate(f, None, c).se)
    assert np.mean(a) < .85 * np.mean(b)


def test_no_change_is_rarely_called_a_change():
    rng, wrong, found = np.random.default_rng(3), 0, 0
    for _ in range(300):
        s = []
        for rate in (.7, .7, .9):
            f, ai, hu = world(rng, rate)
            s.append(wearing_rate(f, ai, check(rng, hu, 80)))
        wrong += compare(s[0], s[1])["verdict"] != "too small to tell"
        found += compare(s[0], s[2])["verdict"] == "rose"
    assert wrong / 300 <= .08 and found / 300 >= .8, (wrong / 300, found / 300)


def test_comparison_place_removes_a_city_wide_trend():
    R = lambda p, se=.02: Rate(p, 0, 1, se, 500, 400, 100, 80, "checked")
    assert compare(R(.7), R(.8))["verdict"] == "rose"
    assert compare(R(.7), R(.8), [(R(.7), R(.8))])["verdict"] == "too small to tell"


def test_edges():
    f = np.arange(30)
    assert wearing_rate(f, [(1, 0)] * 30, [(1, 0)] * 30).low < 1
    assert wearing_rate(f, [(1, 0)] * 30).method == "computer only"
    assert wearing_rate(f, None, [(1, 0)] * 15 + [(1, 1)] * 15).rate == .5
    assert np.isnan(wearing_rate([0], [(0, 0)]).rate)


def test_riders_needed_matches_textbook():
    assert 285 <= riders_needed(.7, .1, alike=1)["by_hand"] <= 300
    x = riders_needed(.7, .1, skill=.7, counted=2000)
    assert x["with_computer"] < x["by_hand"]


def test_plan_prefers_many_unhelmeted_riders_and_admits_doubt():
    R = lambda p, se: Rate(p, 0, 1, se, 500, 400, 100, 80, "checked")
    P = [dict(name="A", rate=R(.5, .02), flow=900), dict(name="B", rate=R(.9, .02), flow=1000),
         dict(name="C", rate=R(.72, .1), flow=600), dict(name="D", rate=R(.74, .1), flow=610)]
    o = plan(P, 2)
    assert o[0]["name"] == "A" and o[0]["advice"] == "drive here next"
    assert {x["advice"] for x in o if x["name"] in "CD"} == {"count more first"}
    assert o[0]["compare_with"] == "B"


def test_plan_with_deaths_balances_the_record_against_the_traffic():
    R = lambda p: Rate(p, 0, 1, .02, 500, 400, 100, 80, "checked")
    P = lambda *d: [dict(name=n, rate=R(.6), flow=f, deaths=x) for n, f, x in zip("ABC", (1000, 1000, 1000), d)]
    o = {x["name"]: x["need"] for x in plan(P(9, 3, 0), 1)}
    assert o["A"] > o["B"] > o["C"] > 0  # no deaths yet does not mean no danger
    saved = 9 / 3 * 10 * .42 * .4 / (1 - .42 * .6)
    assert o["A"] < saved  # nine deaths are partly bad luck, so a little is taken off
    unknown = {x["name"]: x for x in plan(P(9, None, 0), 1)}
    assert o["C"] < unknown["B"]["need"] < o["A"]  # nobody looked it up: go by the traffic
    helmets = [dict(name="low", rate=R(.4), flow=900, deaths=4), dict(name="high", rate=R(.9), flow=900, deaths=5)]
    assert plan(helmets, 1)[0]["name"] == "low"  # helmets can save few where nearly all wear one
    assert plan(P(0, 0, 0), 1)[0]["need"] == pytest.approx(400)  # no deaths on record anywhere: riders without a helmet each hour


def test_a_short_hand_count_is_never_too_sure():
    r = wearing_rate([1, 2], None, [(13, 4), (11, 4)])  # two minutes that happen to look alike
    assert r.low < .5 and r.high > .8


@pytest.mark.parametrize("rule", [check_weights, who_to_check])
def test_asking_more_about_unsure_vehicles_stays_fair(rule):
    """Unsure vehicles are picked more often. The answer must still land on the truth and the range must still hold."""
    rng, off, hit = np.random.default_rng(5), [], 0
    for _ in range(300):
        n = 400
        chance = np.where(rng.random(n) < .3, .5, .08)  # three in ten vehicles are hard to judge
        no = rng.random(n) < np.where(chance == .5, .7, .08)  # and the computer is wrong about them on average
        w = rule(np.c_[np.ones(n), chance])
        assert w[chance == .5].min() > w[chance < .5].max() and w.min() > 0
        k = set(np.argsort(rng.exponential(size=n) / w)[:100].tolist())
        r = wearing_rate(np.arange(n), np.c_[np.ones(n), chance], [(1, int(no[i])) if i in k else None for i in range(n)], weights=w)
        off.append(r.rate - (1 - no.mean()))
        hit += r.low <= 1 - no.mean() <= r.high
    assert abs(np.mean(off)) < .01 and hit / 300 > .92


def test_it_knows_how_sure_it_would_be_if_everybody_were_checked():
    rng, n = np.random.default_rng(3), 600
    no = rng.random(n) < .4
    ai = np.c_[np.ones(n), np.clip(.4 + .4 * (no - .4) + rng.normal(0, .15, n), 0, 1)]
    hand, frame, w = [(1, int(x)) for x in no], np.arange(n) // 4, who_to_check(ai)
    full = wearing_rate(frame, ai, hand).se
    some = []
    for _ in range(60):
        k = set(np.argsort(rng.exponential(size=n) / w)[:100].tolist())
        some.append(wearing_rate(frame, ai, [hand[i] if i in k else None for i in range(n)], weights=w))
    assert np.mean([r.se for r in some]) > 1.4 * full
    assert abs(np.mean([r.se_all for r in some]) / full - 1) < .1
