"""Prints de tela de verdade. Imagens do WhatsApp (IMG-...-WA...) são tratadas como fotos."""
import re
from pathlib import Path

from PIL import Image

from fotoblitz.core.models import Photo

_NAME = re.compile(r"(?i)(screenshot|captura de tela|screen_?shot|screenrecord)")


def is_screenshot(photo: Photo, img: Image.Image, exif: dict) -> bool:
    if exif.get("make") or exif.get("model"):
        return False
    name = Path(photo.rel).name
    if _NAME.search(name):
        return True
    if Path(name).suffix.lower() == ".png":
        w, h = img.size
        if w and h and (h / w >= 1.9 or h / w <= 0.53):
            return True
    return False
