"""Only a moving camera counts as a moving camera, also at night with bright traffic."""
import numpy as np
import pytest

pytest.importorskip("cv2")

from PIL import Image, ImageDraw  # noqa: E402

from helmetgauge.track import Camera  # noqa: E402


def street(k: int, slide: int = 0) -> Image.Image:
    """A dark street with a little detail, and two big bright cars that drive on with every picture."""
    rng = np.random.default_rng(0)
    im = Image.new("L", (1600, 720), 12)
    d = ImageDraw.Draw(im)
    for x, y, s, c in zip(rng.integers(0, 1600, 700), rng.integers(0, 720, 700), rng.integers(6, 24, 700), rng.integers(15, 45, 700)):
        d.rectangle((x, y, x + s, y + s), fill=int(c))
    im = im.crop((slide, 0, slide + 1280, 720))
    d = ImageDraw.Draw(im)
    for x in (60 + 14 * k, 520 + 14 * k):
        d.rectangle((x, 300, x + 380, 430), fill=230)
        d.rectangle((x + 60, 320, x + 160, 370), fill=60)
        d.rectangle((x + 210, 320, x + 320, 370), fill=60)
    return im.convert("RGB")


def shift(pictures) -> np.ndarray:
    camera = Camera()
    return np.array([camera(im) for im in pictures])[-1]


def test_bright_cars_at_night_do_not_move_the_camera():
    assert np.abs(shift(street(k) for k in range(16))).max() < 10


def test_a_camera_that_turns_is_noticed():
    x, y = shift(street(k, slide=10 * k) for k in range(16))
    assert -165 < x < -135 and abs(y) < 10


def test_a_black_picture_is_not_a_moving_camera():
    assert np.allclose(shift(Image.new("RGB", (640, 360)) for _ in range(3)), 0)
