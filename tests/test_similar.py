from pathlib import Path

import numpy as np
from PIL import Image

from fotoblitz.analysis.similar import find_similar, phash_hex
from fotoblitz.core.models import Photo


def scene(seed=0, noise=0):
    rng = np.random.default_rng(seed)
    base = np.kron(rng.integers(0, 255, (16, 16)), np.ones((32, 32))).astype(float)
    if noise:
        base += np.random.default_rng(noise).normal(0, 4, base.shape)
    return Image.fromarray(np.clip(base, 0, 255).astype("uint8")).convert("RGB")


def ph(name):
    return Photo(rel=name, path=Path(name), size=1, mtime=0.0)


def test_phash_is_64_bits():
    assert len(phash_hex(scene())) == 16


def test_burst_grouped():
    items = [(ph("a.jpg"), phash_hex(scene(0, 1)), 0.0),
             (ph("b.jpg"), phash_hex(scene(0, 2)), 2.0),
             (ph("c.jpg"), phash_hex(scene(0, 3)), 4.0),
             (ph("d.jpg"), phash_hex(scene(99)), 5.0)]
    groups = find_similar(items)
    assert [[p.rel for p in g] for g in groups] == [["a.jpg", "b.jpg", "c.jpg"]]


def test_far_in_time_not_grouped():
    h = phash_hex(scene(0))
    assert find_similar([(ph("a.jpg"), h, 0.0), (ph("b.jpg"), h, 3600.0)]) == []


def test_unsorted_input():
    h = phash_hex(scene(0))
    groups = find_similar([(ph("b.jpg"), h, 5.0), (ph("x.jpg"), phash_hex(scene(7)), 100.0), (ph("a.jpg"), h, 1.0)])
    assert [[p.rel for p in g] for g in groups] == [["a.jpg", "b.jpg"]]


def test_phash_without_scipy():
    """O instalador não leva o SciPy: o phash não pode depender dele."""
    import subprocess
    import sys

    code = ("import sys; sys.modules['scipy'] = None; sys.modules['imagehash'] = None\n"
            "from PIL import Image\n"
            "from fotoblitz.analysis.similar import phash_hex\n"
            "print(phash_hex(Image.new('RGB', (64, 64), (10, 20, 30))))")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert len(r.stdout.strip()) == 16


def test_phash_matches_imagehash():
    import imagehash

    for seed in range(8):
        img = scene(seed, noise=seed + 1)
        assert phash_hex(img) == str(imagehash.phash(img))
