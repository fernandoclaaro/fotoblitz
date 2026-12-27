"""Abrir fotos: gira pelo EXIF, abre HEIC (sem codec do Windows), GIF = 1º quadro."""
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError
from pillow_heif import register_heif_opener

register_heif_opener()
Image.MAX_IMAGE_PIXELS = None  # fotos de câmera grandes não são ataque aqui


class ImageLoadError(Exception):
    """A foto não pôde ser aberta (corrompida, vazia ou formato errado)."""


def load_image(path: Path, max_side: int | None = None) -> Image.Image:
    try:
        with Image.open(path) as im:
            if max_side and im.format == "JPEG":
                im.draft("RGB", (max_side, max_side))
            im.seek(0)
            img = ImageOps.exif_transpose(im)
            img = img.convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, EOFError) as e:
        raise ImageLoadError(f"não foi possível abrir {Path(path).name}: {e}") from e
    if max_side:
        img.thumbnail((max_side, max_side))
    return img


def read_exif(path: Path) -> dict[str, object]:
    out: dict[str, object] = {"make": None, "model": None, "datetime": None}
    try:
        with Image.open(path) as im:
            ex = im.getexif()
            for key, tag in (("make", 0x010F), ("model", 0x0110), ("datetime", 0x0132)):
                v = ex.get(tag)
                if isinstance(v, bytes):
                    v = v.decode(errors="ignore")
                if isinstance(v, str):
                    v = v.strip("\x00 ").strip() or None
                out[key] = v
            if not out["datetime"]:
                v = ex.get_ifd(0x8769).get(0x9003)  # DateTimeOriginal
                out["datetime"] = v.strip() if isinstance(v, str) and v.strip() else None
    except Exception:
        pass
    return out
