"""Carregar fotos fora da thread da tela (a próxima já vem pré-carregada)."""
from concurrent.futures import Future, ThreadPoolExecutor

from PIL import Image
from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QImage

from fotoblitz.core.imageio import ImageLoadError, load_image
from fotoblitz.core.models import Photo


def pil_to_qimage(img: Image.Image) -> QImage:
    img = img.convert("RGB")
    w, h = img.size
    return QImage(img.tobytes("raw", "RGB"), w, h, 3 * w, QImage.Format_RGB888).copy()


class ImageLoader(QObject):
    """Emite ready(rel, QImage|None) quando a foto termina de carregar (None = não abriu)."""

    ready = Signal(str, object)

    def __init__(self, max_side: int = 2560, parent=None):
        super().__init__(parent)
        self.max_side = max_side
        self._pool = ThreadPoolExecutor(max_workers=2)
        self._jobs: dict[str, Future] = {}

    def _load(self, photo: Photo):
        try:
            return pil_to_qimage(load_image(photo.path, max_side=self.max_side))
        except (ImageLoadError, OSError, ValueError, MemoryError):
            return None

    def request(self, photo: Photo) -> None:
        fut = self._jobs.get(photo.rel)
        if fut is None:
            fut = self._pool.submit(self._load, photo)
            self._jobs[photo.rel] = fut
        fut.add_done_callback(lambda f, rel=photo.rel: self.ready.emit(rel, f.result()))

    def prefetch(self, photo: Photo) -> None:
        if photo.rel not in self._jobs:
            self._jobs[photo.rel] = self._pool.submit(self._load, photo)

    def keep_only(self, rels: set[str]) -> None:
        for rel in list(self._jobs):
            if rel not in rels:
                self._jobs.pop(rel).cancel()

    def shutdown(self) -> None:
        self._pool.shutdown(wait=False, cancel_futures=True)
