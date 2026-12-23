import numpy as np

from helmetgauge.track import Tracker, count_of, together
from helmetgauge.vision import Person, Vehicle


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


def look(no, read, two=0.0, no2=None):
    P = [Person((0, 0, 9), (0, 0, 9, 9), .9, [], "driver", no, no, read, True)]
    if no2 is not None:
        P.append(Person((0, 0, 9), (0, 0, 9, 9), .9, [], "passenger", no2, no2, read, False))
    return Vehicle((0, 0, 100, 200), .9, P, [], .95, two)


def test_clear_looks_beat_blurred_ones():
    j = together([look(.9, .1), look(.05, .95), look(.05, .9), look(.8, .1)])
    a, n = count_of(j)
    assert n / a < .15


def test_driver_and_passenger_are_counted_apart():
    j = together([look(.05, .95, .97, .9)] * 3)
    d, p, both = count_of(j, "driver"), count_of(j, "passenger"), count_of(j)
    assert d[1] / d[0] < .1 and p[1] / p[0] > .8 and abs(d[0] + p[0] - both[0]) < 1e-9 and both[0] > 1.5


def test_nobody_found_gives_no_answer():
    assert together([Vehicle((0, 0, 9, 9), .5)]) is None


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
