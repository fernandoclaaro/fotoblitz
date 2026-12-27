import numpy as np
from PIL import Image

from fotoblitz.analysis.quality import BLUR_MAX, DARK_MAX, brightness, is_blurry_or_dark, sharpness


def checker(n=800, sq=8):
    a = (np.indices((n, n)).sum(axis=0) // sq % 2 * 255).astype("uint8")
    return Image.fromarray(a).convert("RGB")


def test_flat_is_blurry():
    img = Image.new("RGB", (800, 600), (120, 120, 120))
    assert sharpness(img) < BLUR_MAX and is_blurry_or_dark(img)


def test_checker_is_sharp():
    img = checker()
    assert sharpness(img) > BLUR_MAX and not is_blurry_or_dark(img)


def test_dark():
    img = checker().point(lambda v: v * 0.05)
    assert brightness(img) < DARK_MAX and is_blurry_or_dark(img)


def test_brightness_range():
    assert brightness(Image.new("RGB", (10, 10), (255, 255, 255))) == 255
