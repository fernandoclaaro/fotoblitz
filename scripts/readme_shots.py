"""Gera as imagens do README (docs/imagens) com fotos sintéticas. Nenhuma foto real.

Uso:  set QT_QPA_PLATFORM=offscreen && python scripts/readme_shots.py
"""
import os
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "imagens"


def paisagem(seed: int, w=1600, h=1067) -> Image.Image:
    rng = np.random.default_rng(seed)
    top, bottom = rng.integers(60, 200, 3), rng.integers(20, 120, 3)
    grad = np.linspace(0, 1, h)[:, None, None]
    sky = (top * (1 - grad) + bottom * grad).astype(np.uint8).repeat(w, axis=1)
    im = Image.fromarray(sky)
    d = ImageDraw.Draw(im)
    sx, sy = int(rng.integers(300, 1300)), int(rng.integers(150, 400))
    d.ellipse((sx - 90, sy - 90, sx + 90, sy + 90), fill=(255, 214, 120))
    for k in range(3):
        base = h - 200 + k * 60
        pts = [(0, h)] + [(x, base - int(rng.integers(0, 260 - k * 60))) for x in range(0, w + 200, 200)] + [(w, h)]
        c = tuple(int(v) for v in rng.integers(20, 90, 3) + k * 25)
        d.polygon(pts, fill=c)
    return im.filter(ImageFilter.GaussianBlur(1.2))


def main() -> None:
    tmp = Path(tempfile.mkdtemp())
    os.environ["FOTOBLITZ_CONFIG_DIR"] = str(tmp / "cfg")
    folder = tmp / "Viagem 2025"
    folder.mkdir()
    burst = paisagem(7)
    for i in range(6):
        if i < 3:  # rajada: a mesma cena com leve deslocamento e foco diferente
            im = burst.crop((i * 12, i * 6, 1600 - 24 + i * 12, 1067 - 12 + i * 6)).resize((1600, 1067))
            im = im.filter(ImageFilter.GaussianBlur([0, 2.5, 1.2][i]))
        else:
            im = paisagem(10 + i)
        im.save(folder / f"IMG_{2040 + i}.jpg", quality=90)
    from PySide6.QtWidgets import QApplication, QMessageBox

    QMessageBox.information = lambda *a, **k: None
    from fotoblitz.core.models import Decision, Group
    from fotoblitz.ui.app import MainWindow
    from fotoblitz.ui.style import STYLESHEET

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLESHEET)
    w = MainWindow(detector_factory=lambda: None)
    w.resize(1200, 760)
    w.show()
    w.open_folder(folder, False)
    base = {"brilho": 100.0, "print": False}
    for i, p in enumerate(w.photos):
        w.state.analysis_put(p, {**base, "pessoa": "sem_pessoa" if i >= 3 else "pessoa",
                                 "nitidez": 300.0 + i * 50, "phash": "ffffffffffffffff" if i < 3 else f"{i:016x}",
                                 "ts": float(i)})
    w.show_panel()
    w.panel.set_progress(6, 6)
    w.panel.findChild(type(w.panel.title), "subtitle")
    for lab in w.panel.findChildren(type(w.panel.title)):
        if lab.text() == str(folder):
            lab.setText(r"C:\Users\Voce\Pictures\Viagem 2025")
    app.processEvents()
    OUT.mkdir(parents=True, exist_ok=True)
    w.grab().save(str(OUT / "painel.png"))

    def settle(view, cond, n=150):
        for _ in range(n):
            app.processEvents()
            time.sleep(0.02)
            if cond():
                break

    w.review_group(Group.SEM_PESSOA)
    v = w.stack.currentWidget()
    w.resize(1200, 760)
    v.session.state.set_decision(v.session.current.rel, Decision.APAGAR)
    v.show_current()
    settle(v, lambda: v._pix is not None)
    v._fit()
    app.processEvents()
    v.grab().save(str(OUT / "revisao.png"))
    v.closed.emit()
    app.processEvents()

    w.review_group(Group.PARECIDAS)
    s = w.stack.currentWidget()
    w.resize(1200, 760)
    settle(s, lambda: all(t.pix is not None for t in s.tiles.values()))
    for t in s.tiles.values():
        t.fit()
    app.processEvents()
    s.grab().save(str(OUT / "parecidas.png"))
    print("imagens salvas em", OUT)


if __name__ == "__main__":
    main()
