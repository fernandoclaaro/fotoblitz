"""Análise em segundo plano: roda numa QThread, grava cada resultado no
`.fotoblitz/` assim que termina (fechar no meio não perde nada) e, na
próxima vez, pula o que já foi analisado."""
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QObject, QThread, Signal

from fotoblitz.analysis.quality import BLUR_MAX, DARK_MAX, brightness, sharpness
from fotoblitz.analysis.screenshots import is_screenshot
from fotoblitz.analysis.similar import find_similar, phash_hex
from fotoblitz.core.imageio import ImageLoadError, load_image, read_exif
from fotoblitz.core.models import Decision, Group, Photo
from fotoblitz.core.state import FolderState

ANALYSIS_SIDE = 1280


def _timestamp(photo: Photo, exif: dict) -> float:
    dt = exif.get("datetime")
    if isinstance(dt, str):
        try:
            return datetime.strptime(dt[:19], "%Y:%m:%d %H:%M:%S").timestamp()
        except ValueError:
            pass
    return photo.mtime


def analyze_photo(photo: Photo, detector) -> dict:
    exif = read_exif(photo.path)
    try:
        img = load_image(photo.path, max_side=ANALYSIS_SIDE)
    except ImageLoadError:
        return {"pessoa": "erro", "nitidez": None, "brilho": None, "print": False,
                "phash": None, "ts": photo.mtime}
    data = {
        "nitidez": sharpness(img),
        "brilho": brightness(img),
        "print": is_screenshot(photo, img, exif),
        "phash": phash_hex(img),
        "ts": _timestamp(photo, exif),
    }
    if detector is not None:
        try:
            data["pessoa"] = detector.classify(img)
        except Exception:
            data["pessoa"] = "erro"
    return data


class _Worker(QThread):
    step = Signal(int, int)

    def __init__(self, photos: list[Photo], state: FolderState, detector):
        super().__init__()
        self.photos, self.state, self.detector = photos, state, detector
        self._stop = False

    def run(self) -> None:
        todo = [p for p in self.photos if self.state.analysis_get(p) is None]
        done_before = len(self.photos) - len(todo)
        total = len(self.photos)
        for i, p in enumerate(todo, 1):
            if self._stop:
                break
            try:
                data = analyze_photo(p, self.detector)
            except Exception:  # noqa: BLE001 - imagem gigante, bug de biblioteca etc.: grava erro e segue
                data = {"pessoa": "erro", "nitidez": None, "brilho": None, "print": False,
                        "phash": None, "ts": p.mtime}
            try:
                self.state.analysis_put(p, data)
            except OSError:
                pass
            self.step.emit(done_before + i, total)


class AnalysisRunner(QObject):
    progress = Signal(int, int)
    finished = Signal()

    def __init__(self, detector=None, parent: QObject | None = None):
        super().__init__(parent)
        self.detector = detector
        self._worker: _Worker | None = None

    @property
    def running(self) -> bool:
        return self._worker is not None and self._worker.isRunning()

    def start(self, root: Path, photos: list[Photo], state: FolderState) -> None:
        self.stop()
        w = _Worker(photos, state, self.detector)
        w.step.connect(self.progress)
        w.finished.connect(self._on_done)
        self._worker = w
        w.start()

    def _on_done(self) -> None:
        self.finished.emit()

    def stop(self) -> None:
        if self._worker is not None:
            self._worker._stop = True

    def wait(self, ms: int = 30000) -> None:
        if self._worker is not None:
            self._worker.wait(ms)


def similar_groups(photos: list[Photo], state: FolderState) -> list[list[Photo]]:
    items = []
    for p in photos:
        if state.decisions.get(p.rel) == Decision.APAGADA:
            continue
        d = state.analysis_get(p)
        if d and d.get("phash"):
            items.append((p, d["phash"], float(d.get("ts", p.mtime))))
    return find_similar(items)


def groups_from_state(photos: list[Photo], state: FolderState) -> dict[Group, list[Photo]]:
    keys = (Group.SEM_PESSOA, Group.DUVIDOSA, Group.BORRADA, Group.PRINT, Group.PARECIDAS)
    out: dict[Group, list[Photo]] = {k: [] for k in keys}
    for p in photos:
        if state.decisions.get(p.rel) == Decision.APAGADA:
            continue
        d = state.analysis_get(p)
        if not d:
            continue
        pessoa = d.get("pessoa")
        if pessoa == "sem_pessoa":
            out[Group.SEM_PESSOA].append(p)
        elif pessoa == "duvidosa":
            out[Group.DUVIDOSA].append(p)
        nit, bri = d.get("nitidez"), d.get("brilho")
        if nit is not None and bri is not None and (nit < BLUR_MAX or bri < DARK_MAX):
            out[Group.BORRADA].append(p)
        if d.get("print"):
            out[Group.PRINT].append(p)
    out[Group.PARECIDAS] = [p for g in similar_groups(photos, state) for p in g]
    return out
