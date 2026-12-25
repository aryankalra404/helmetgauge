import numpy as np
import pytest

from helmetgauge.riders import count_of, together
from helmetgauge.track import Tracker, facts, passing

pytest.importorskip("scipy")
pytest.importorskip("cv2")


def run(paths, seconds, miss=0.0, camera=lambda t: (0, 0), seed=0):
    """paths: function of time -> box or None, one for each two-wheeler."""
    rng, T, done = np.random.default_rng(seed), Tracker(), []
    for t in np.arange(0, seconds, 1 / 8):
        c, found = camera(t), []
        for p in paths:
            b = p(t)
            if b and rng.random() >= miss:
                n = rng.normal(0, .015 * b[3], 4)
                found.append(((b[0] + c[0] + n[0], b[1] + c[1] + n[1], b[2] + n[2], b[3] + n[3]), .8))
        done += T.step(float(t), found, camera=c)
    return done + T.end()


def cross(start, speed, y, h=200, x0=0):
    return lambda t: (x0 + speed * (t - start), y, .6 * h, h) if t >= start and x0 + speed * (t - start) < 1920 else None


def test_each_two_wheeler_is_followed_once():
    P = [cross(i * 1.3, 380, 200 + 90 * (i % 5)) for i in range(20)]
    assert np.mean([len(run(P, 35, miss=.15, seed=s)) for s in range(6)]) < 21


def test_fast_bikes_are_not_split():
    P = [cross(i * .8, 1200, 200 + 90 * (i % 5)) for i in range(20)]
    assert 19 <= np.mean([len(run(P, 25, miss=.1, seed=s)) for s in range(6)]) <= 21.5


def test_waiting_at_the_signal_is_one_rider_not_many():
    waits = lambda t: (600, 500, 120, 200) if t < 60 else (600 + 300 * (t - 60), 500, 120, 200) if t < 64 else None
    k = run([waits, cross(5, 400, 460), cross(20, 400, 470)], 70, miss=.1)
    assert len(k) == 3


def test_a_short_time_behind_a_bus_does_not_make_a_new_rider():
    p = cross(0, 300, 400)
    assert len(run([lambda t: None if 2 < t < 2.9 else p(t)], 8)) == 1


def test_a_moving_camera_does_not_make_a_parked_bike_travel():
    k = run([lambda t: (800, 400, 120, 200)], 6, camera=lambda t: (60 * t, 10 * t))
    assert len(k) == 1 and k[0].moved < .3


PLAIN = np.tile([1.0, 0.0, 0.0], (7, 1))


def look(no, read, ridden=4.0, two=-4.0, no2=0.0):
    lo = lambda p: np.log(p / (1 - p))
    return [ridden, two, -5, lo(no), no2, lo(read), 3]


def test_clear_looks_beat_blurred_ones():
    p = together([look(.9, .1), look(.05, .95), look(.05, .9), look(.8, .1)], PLAIN)
    assert p["no_driver"] < .15


def test_driver_and_passenger_are_counted_apart():
    p = together([look(.05, .95, two=3, no2=3)] * 3, PLAIN)
    d, q, both = count_of(p, "driver"), count_of(p, "passenger"), count_of(p)
    assert d[1] / d[0] < .1 and q[1] / q[0] > .8 and abs(d[0] + q[0] - both[0]) < 1e-9 and both[0] > 1.5


def test_parked_bikes_and_doubtful_finds_hardly_count():
    k = run([lambda t: (800, 400, 120, 200)], 6)[0]
    rides = run([cross(0, 300, 400)], 6)[0]
    assert passing(.9, facts(k)) < .75 < passing(.97, facts(rides))
    assert passing(.9, dict(unsure=True)) < .2


def test_colours_tell_two_bikes_apart():
    import numpy as np
    from helmetgauge.track import alike, colours_of

    im = np.zeros((200, 400, 3), np.uint8)
    im[:, :200], im[:, 200:] = (200, 30, 30), (230, 230, 230)
    red, white = colours_of(im, (20, 20, 100, 150)), colours_of(im, (240, 20, 100, 150))
    assert alike(red, red) > .99 and alike(red, white) < .3


def test_a_bike_that_looks_different_does_not_take_over_a_track():
    from helmetgauge.track import Tracker

    a, b = np.eye(4)[0], np.eye(4)[1]
    T, done = Tracker(), []
    for k in range(24):
        t = k / 8
        found = [((400, 300, 100, 200), .9, a)] if t < 1.2 else [((410, 300, 100, 200), .9, b)] if t > 1.8 else []
        done += T.step(t, found)
    assert len(done + T.end()) == 2


def test_one_leaves_and_another_comes_in_at_the_same_edge():
    def out_then_in(t):
        reach = 500 - 450 * t / 1.5 if t < 1.5 else 50 + 450 * (t - 1.5) / 1.5  # how far it reaches in from the left edge
        return (max(0, reach - 200), 400, min(200, reach), 300)
    k = Tracker(width=1920)
    done = [d for i in range(25) for d in k.step(i / 8, [(out_then_in(i / 8), .9)])] + k.end()
    assert len(done) == 2


def test_two_who_cross_keep_their_own_way():
    k = run([lambda t: (100 + 700 * t, 400, 120, 200), lambda t: (1700 - 700 * t, 410, 120, 200)], 2.2)
    assert len(k) == 2 and sorted(np.sign(q.boxes[-1][0] - q.boxes[0][0]) for q in k) == [-1, 1]


def test_a_rider_close_to_the_camera_gets_the_whole_box():
    from helmetgauge.vision import Vehicle, with_close

    far, bike_only = Vehicle((50, 50, 40, 90), .8), Vehicle((400, 300, 200, 200), .9)
    whole, alone = Vehicle((400, 200, 200, 300), .7), Vehicle((800, 100, 250, 400), .6)
    got = with_close([bike_only, far], [whole, alone])
    assert [v.box for v in got] == [far.box, whole.box, alone.box]
    assert with_close([whole], [Vehicle((402, 205, 196, 290), .9)]) == [whole]  # as good as the same: keep the usual box


def test_a_rider_going_away_is_counted_once():
    """It shrinks and slows down on screen, and is hidden for half a second on the way."""
    T, done = Tracker(), []
    for i in range(40):
        t = i / 8
        h = 900 / (1 + 1.4 * t)
        if 5 <= i <= 8:
            found = []
        else:
            found = [((600 + 1.6 * h, 500 + .3 * h, .6 * h, h), .9)]
        done += T.step(t, found)
    done += T.end()
    assert len(done) == 1 and len(done[0].times) == 36
