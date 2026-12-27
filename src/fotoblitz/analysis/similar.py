"""Parecidas: fotos de rajada (quase iguais, tiradas segundos uma da outra)."""
import numpy as np
from PIL import Image

from fotoblitz.core.models import Photo

_N = 32
_k = np.arange(_N)[:, None]
_DCT = 2 * np.cos(np.pi * (2 * np.arange(_N)[None, :] + 1) * _k / (2 * _N))  # DCT-II (como scipy.fftpack.dct)


def phash_hex(img: Image.Image) -> str:
    """Hash perceptual de 64 bits, idêntico ao `imagehash.phash` mas só com numpy
    (o instalador não leva o SciPy)."""
    px = np.asarray(img.convert("L").resize((_N, _N), Image.LANCZOS), dtype=np.float64)
    low = (_DCT @ px @ _DCT.T)[:8, :8]
    bits = (low > np.median(low)).flatten()
    return f"{int(''.join('1' if b else '0' for b in bits), 2):016x}"


def _dist(a: str, b: str) -> int:
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def find_similar(items: list[tuple[Photo, str, float]], max_distance: int = 4, max_gap_s: float = 10.0) -> list[list[Photo]]:
    items = sorted(items, key=lambda t: (t[2], t[0].rel))
    groups: list[list[Photo]] = []
    cur: list[Photo] = []
    prev = None
    for photo, h, ts in items:
        if prev is not None and ts - prev[2] <= max_gap_s and _dist(h, prev[1]) <= max_distance:
            cur.append(photo)
        else:
            if len(cur) >= 2:
                groups.append(cur)
            cur = [photo]
        prev = (photo, h, ts)
    if len(cur) >= 2:
        groups.append(cur)
    return groups
