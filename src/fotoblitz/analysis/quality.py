"""Borradas e escuras (numpy puro)."""
import numpy as np
from PIL import Image

BLUR_MAX = 20.0  # variância do Laplaciano abaixo disso = borrada (calibrado, ver scripts/calibrar.py)
DARK_MAX = 25.0  # brilho médio (0-255) abaixo disso = escura


def _gray(img: Image.Image, side: int = 512) -> np.ndarray:
    g = img.convert("L")
    g.thumbnail((side, side))
    return np.asarray(g, dtype=np.float32)


def sharpness(img: Image.Image) -> float:
    a = _gray(img)
    if a.shape[0] < 3 or a.shape[1] < 3:
        return 0.0
    lap = a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:] - 4 * a[1:-1, 1:-1]
    return float(lap.var())


def brightness(img: Image.Image) -> float:
    return float(_gray(img, 256).mean())


def is_blurry_or_dark(img: Image.Image) -> bool:
    return brightness(img) < DARK_MAX or sharpness(img) < BLUR_MAX
