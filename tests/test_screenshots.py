from pathlib import Path

from PIL import Image

from fotoblitz.analysis.screenshots import is_screenshot
from fotoblitz.core.models import Photo

NO_EXIF = {"make": None, "model": None, "datetime": None}


def ph(name):
    return Photo(rel=name, path=Path(name), size=1, mtime=0.0)


def img(w, h, fmt):
    i = Image.new("RGB", (w, h))
    i.format = fmt
    return i


def test_screenshot_name():
    assert is_screenshot(ph("Screenshot_20250101.png"), img(1080, 1920, "PNG"), NO_EXIF)
    assert is_screenshot(ph("Captura de Tela 2025.jpg"), img(800, 600, "JPEG"), NO_EXIF)


def test_whatsapp_never_by_itself():
    assert not is_screenshot(ph("IMG-20250101-WA0001.jpg"), img(1080, 1920, "JPEG"), NO_EXIF)


def test_camera_exif_wins():
    exif = {"make": "samsung", "model": "SM-A515F", "datetime": None}
    assert not is_screenshot(ph("Screenshot_1.png"), img(1080, 1920, "PNG"), exif)


def test_tall_png_without_exif():
    assert is_screenshot(ph("qualquer.png"), img(1080, 2340, "PNG"), NO_EXIF)
    assert not is_screenshot(ph("qualquer.png"), img(1200, 900, "PNG"), NO_EXIF)
