"""Parecidas (rajada): um grupo por vez, lado a lado. A mais nítida vem MANTER, as outras APAGAR."""
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from fotoblitz.core.models import Decision, Photo
from fotoblitz.core.state import FolderState
from fotoblitz.ui import review_view
from fotoblitz.ui.images import ImageLoader
from fotoblitz.ui.style import GREEN, RED

HELP = "clique = trocar MANTER/APAGAR     duplo clique = ampliar     Enter = próximo grupo     F = finalizar     Esc = sair"


class _Tile(QLabel):
    def __init__(self, view: "SimilarView", photo: Photo):
        super().__init__()
        self.view, self.photo, self.pix = view, photo, None
        self.setAlignment(Qt.AlignCenter)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.setCursor(Qt.PointingHandCursor)

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.LeftButton:
            self.view.toggle(self.photo)

    def mouseDoubleClickEvent(self, e) -> None:
        self.view.toggle(self.photo)  # desfaz o clique que veio junto
        self.view.zoom(self.photo)

    def set_image(self, qimg) -> None:
        self.pix = QPixmap.fromImage(qimg) if qimg is not None else None
        self.fit()

    def fit(self) -> None:
        if self.pix is not None:
            self.setPixmap(self.pix.scaled(self.size() * 0.96, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            self.setText("Não foi possível abrir")

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        self.fit()


class SimilarView(QWidget):
    done = Signal()
    closed = Signal()
    back_to_panel = Signal()
    deleted = Signal(object)

    def __init__(self, groups: list[list[Photo]], state: FolderState, root: Path, universe: list[Photo],
                 read_only: bool = False, parent=None):
        super().__init__(parent)
        self.groups, self.state, self.root, self.universe, self.read_only = groups, state, Path(root), universe, read_only
        self.gi = 0
        self.choice: dict[str, Decision] = {}
        self.tiles: dict[str, _Tile] = {}
        self.shown: set[str] = set()     # fotos do grupo que já apareceram na tela
        self.clicked: set[str] = set()   # fotos em que a pessoa clicou
        self.setFocusPolicy(Qt.StrongFocus)
        self.setStyleSheet("background: black; color: white;")
        self.loader = ImageLoader(max_side=1600, parent=self)
        self.loader.ready.connect(self._on_ready)
        self.top = QLabel()
        self.top.setStyleSheet("font-size: 14pt; padding: 6px 10px;")
        self.row = QHBoxLayout()
        self.row.setSpacing(10)
        footer = QLabel(HELP)
        footer.setAlignment(Qt.AlignCenter)
        footer.setStyleSheet("color: #DDDDDD; font-size: 13pt; padding: 6px;")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 12, 12, 8)
        lay.addWidget(self.top)
        lay.addLayout(self.row, 1)
        lay.addWidget(footer)

    def start(self) -> None:
        self.show_group()
        self.setFocus()

    def _default_choice(self, group: list[Photo]) -> dict[str, Decision]:
        def sharp(p):
            d = self.state.analysis_get(p) or {}
            return d.get("nitidez") or 0.0

        best = max(group, key=sharp)
        out = {}
        for p in group:
            saved = self.state.decisions.get(p.rel)
            if saved in (Decision.MANTER, Decision.APAGAR):
                out[p.rel] = saved
            else:
                out[p.rel] = Decision.MANTER if p is best else Decision.APAGAR
        return out

    def show_group(self) -> None:
        while self.row.count():
            w = self.row.takeAt(0).widget()
            if w:
                w.deleteLater()
        self.tiles.clear()
        self.shown.clear()
        self.clicked.clear()
        if self.gi >= len(self.groups):
            self.done.emit()
            return
        group = [p for p in self.groups[self.gi] if p.path.exists()]
        self.choice = self._default_choice(group) if group else {}
        self.top.setText(f"Parecidas    grupo {self.gi + 1} de {len(self.groups)}    ({len(group)} fotos)")
        for p in group:
            t = _Tile(self, p)
            self.tiles[p.rel] = t
            self.row.addWidget(t, 1)
            self.loader.request(p)
            self._paint(p)
        self.loader.keep_only({p.rel for p in group})

    def _paint(self, p: Photo) -> None:
        color = GREEN if self.choice.get(p.rel) == Decision.MANTER else RED
        self.tiles[p.rel].setStyleSheet(f"border: 6px solid {color}; color: #BBBBBB;")

    def _on_ready(self, rel: str, qimg) -> None:
        if rel in self.tiles:
            self.tiles[rel].set_image(qimg)
            self.shown.add(rel)

    def toggle(self, p: Photo) -> None:
        cur = self.choice.get(p.rel)
        self.choice[p.rel] = Decision.APAGAR if cur == Decision.MANTER else Decision.MANTER
        self.clicked.add(p.rel)
        if p.rel in self.tiles:
            self._paint(p)

    def zoom(self, p: Photo) -> None:
        t = self.tiles.get(p.rel)
        if not t or t.pix is None:
            return
        dlg = QDialog(self)
        dlg.setWindowTitle(Path(p.rel).name)
        dlg.setStyleSheet("background: black;")
        lab = QLabel()
        lab.setAlignment(Qt.AlignCenter)
        scr = self.screen().availableGeometry().size() * 0.9
        lab.setPixmap(t.pix.scaled(scr, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        QVBoxLayout(dlg).addWidget(lab)
        dlg.exec()

    def _commit(self, only_clicked: bool = False) -> None:
        """Grava as escolhas só das fotos que apareceram na tela (Esc: só as que a pessoa clicou)."""
        for rel, d in self.choice.items():
            if rel not in self.shown or (only_clicked and rel not in self.clicked):
                continue
            if self.state.decisions.get(rel) != d:
                self.state.set_decision(rel, d)

    def keyPressEvent(self, e) -> None:
        k = e.key()
        if e.isAutoRepeat() and k in review_view.NO_REPEAT:
            return
        if k in (Qt.Key_Return, Qt.Key_Enter):
            self._commit()
            self.gi += 1
            self.show_group()
        elif k == Qt.Key_F:
            self._commit()
            marked = self.state.marked([p for p in self.universe if p.path.exists()])
            here = {p.rel for g in self.groups for p in g}
            rep = review_view.confirm_and_remove(self, self.root, marked, self.read_only, here=here)
            if rep is not None:
                for rel in rep.trashed + rep.moved:
                    self.state.set_decision(rel, Decision.APAGADA)
                self.deleted.emit(rep)
                self.loader.shutdown()
                self.back_to_panel.emit()
        elif k == Qt.Key_Escape:
            self._commit(only_clicked=True)
            self.loader.shutdown()
            self.closed.emit()
        else:
            super().keyPressEvent(e)
