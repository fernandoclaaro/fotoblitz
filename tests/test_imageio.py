from pathlib import Path

import pillow_heif
import pytest
from PIL import Image

from fotoblitz.core.imageio import ImageLoadError, load_image, read_exif


def test_exif_rotation(tmp_path, make_image):
    p = make_image(tmp_path / "r.jpg", size=(800, 600), exif={0x0112: 6})
    assert load_image(p).size == (600, 800)


def test_max_side(tmp_path, make_image):
    p = make_image(tmp_path / "big.jpg", size=(4000, 3000))
    assert max(load_image(p, max_side=1000).size) <= 1000


def test_heic_opens(tmp_path):
    p = tmp_path / "a.heic"
    pillow_heif.from_pillow(Image.new("RGB", (320, 240), (10, 200, 30))).save(p)
    img = load_image(p)
    assert img.size == (320, 240) and img.mode == "RGB"


def test_gif_first_frame(tmp_path):
    p = tmp_path / "a.gif"
    frames = [Image.new("RGB", (50, 40), c) for c in [(255, 0, 0), (0, 0, 255)]]
    frames[0].save(p, save_all=True, append_images=frames[1:])
    img = load_image(p)
    assert img.size == (50, 40) and img.getpixel((5, 5))[0] > 200


def test_corrupt_raises(tmp_path):
    bad = tmp_path / "bad.jpg"
    bad.write_text("isto não é uma foto")
    empty = tmp_path / "empty.jpg"
    empty.write_bytes(b"")
    for p in (bad, empty):
        with pytest.raises(ImageLoadError):
            load_image(p)


def test_read_exif_missing(tmp_path, make_image):
    p = make_image(tmp_path / "a.png")
    assert read_exif(p) == {"make": None, "model": None, "datetime": None}


def test_read_exif_present(tmp_path, make_image):
    p = make_image(tmp_path / "c.jpg", exif={0x010F: "samsung", 0x0110: "SM-A515F", 0x0132: "2025:06:21 05:58:55"})
    assert read_exif(p) == {"make": "samsung", "model": "SM-A515F", "datetime": "2025:06:21 05:58:55"}
