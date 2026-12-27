"""Revisão foto a foto em tela cheia: 1 manter, 2 apagar, setas, F finalizar, Esc sair."""
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMessageBox, QSizePolicy, QVBoxLayout, QWidget

from fotoblitz import config
from fotoblitz.core.models import Decision, Photo
from fotoblitz.core.trash import APAGADAS_DIR, DeleteReport, has_recycle_bin, recycle_bin_fits, remove_photos
from fotoblitz.review.session import ReviewSession
from fotoblitz.ui.images import ImageLoader
from fotoblitz.ui.style import GREEN, RED, fmt_int, fmt_mb, fotos

PREMARK_NOTICE = "Estas fotos já vêm marcadas para apagar. Aperte 1 para salvar as que quiser manter."
HELP = "1 = manter     2 = apagar     ← voltar     → pular     F = finalizar     Esc = sair"


NO_REPEAT = {Qt.Key_1, Qt.Key_2, Qt.Key_Left, Qt.Key_Right, Qt.Key_F, Qt.Key_Return, Qt.Key_Enter}


def confirm_and_remove(parent: QWidget, root: Path, photos: list[Photo], read_only: bool = False,
                       here: set[str] | None = None) -> DeleteReport | None:
    """Pergunta e apaga (Lixeira) ou move para 'FotoBlitz - Apagadas'. None = nada feito.
    here = fotos da tela atual (para dizer quantas vêm de outros grupos)."""
    if read_only:
        QMessageBox.information(parent, "FotoBlitz", "Esta pasta é somente leitura: não dá para apagar daqui.")
        return None
    if not photos:
        QMessageBox.information(parent, "FotoBlitz", "Nenhuma foto marcada para apagar.")
        return None
    size = sum(p.size for p in photos)
    has_bin = has_recycle_bin(root)
    trash = has_bin and recycle_bin_fits(root, size)
    if trash:
        text = f"Mandar {fotos(len(photos))} ({fmt_mb(size)}) para a Lixeira?"
    elif has_bin:
        text = (f"A Lixeira deste disco não comporta {fotos(len(photos))} ({fmt_mb(size)}) ou está configurada "
                f"para apagar na hora. Para não perder nada, mover para a pasta '{APAGADAS_DIR}'? "
                "Nada será apagado de vez.")
    else:
        text = (f"Este local não tem Lixeira. Mover {fotos(len(photos))} ({fmt_mb(size)}) para a pasta "
                f"'{APAGADAS_DIR}'? Nada será apagado de vez.")
    if here is not None:
        n_here = sum(1 for p in photos if p.rel in here)
        n_other = len(photos) - n_here
        if n_other:
            text += (f"\n\nSão todas as fotos marcadas para apagar nesta pasta: {fmt_int(n_here)} desta tela "
                     f"e {fmt_int(n_other)} de outros grupos ou de outras vezes.")
    if QMessageBox.question(parent, "FotoBlitz", text) != QMessageBox.Yes:
        return None
    rep = remove_photos(root, photos, use_trash=trash)
    if rep.failed:
        QMessageBox.information(parent, "FotoBlitz",
                                f"{fotos(len(rep.failed))} não puderam ser apagadas "
                                "(podem estar abertas em outro programa). As outras foram.")
    return rep


class ReviewView(QWidget):
    closed = Signal()
    back_to_panel = Signal()
    deleted = Signal(object)  # DeleteReport

    def __init__(self, session: ReviewSession, root: Path, read_only: bool = False, title: str = "", parent=None):
        super().__init__(parent)
        self.session, self.root, self.read_only, self.title = session, Path(root), read_only, title
        self.setFocusPolicy(Qt.StrongFocus)
        self.setStyleSheet("background: black;")
        self.loader = ImageLoader(parent=self)
        self.loader.ready.connect(self._on_ready)
        self._pix: QPixmap | None = None

        self.top = QLabel()
        self.top.setStyleSheet("color: white; background: rgba(0,0,0,150); font-size: 14pt; padding: 6px 10px;")
        self.badge = QLabel()
        self.badge.setStyleSheet("font-size: 20pt; font-weight: bold; padding: 4px 14px;")
        self.image = QLabel()
        self.image.setAlignment(Qt.AlignCenter)
        self.image.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.image.setStyleSheet("color: #BBBBBB; font-size: 16pt;")
        footer = QLabel(HELP)
        footer.setAlignment(Qt.AlignCenter)
        footer.setStyleSheet("color: #DDDDDD; font-size: 13pt; padding: 6px;")

        bar = QHBoxLayout()
        bar.addWidget(self.top)
        bar.addStretch(1)
        bar.addWidget(self.badge)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 12, 12, 8)
        lay.addLayout(bar)
        lay.addWidget(self.image, 1)
        lay.addWidget(footer)

    # ---------- ciclo ----------
    def start(self) -> None:
        self.show_current()
        self.setFocus()
        if self.session.premark and not config.premark_notice_seen():
            QMessageBox.information(self, "FotoBlitz", PREMARK_NOTICE)
            config.set_premark_notice_seen()

    def show_current(self) -> None:
        s = self.session
        cur = s.current
        if cur is None:
            self.top.setText("Nenhuma foto aqui.")
            self.image.clear()
            self.image.setText("Nenhuma foto para revisar.")
            self.badge.setText("")
            return
        c = s.counts()
        when = datetime.fromtimestamp(cur.mtime).strftime("%d/%m/%Y %H:%M")
        prefix = f"{self.title}    " if self.title else ""
        self.top.setText(f"{prefix}{fmt_int(s.index + 1)} / {fmt_int(s.total)}    {Path(cur.rel).name}    {when}"
                         f"    manter: {fmt_int(c['manter'])}   apagar: {fmt_int(c['apagar'])}")
        d = s.decision_of(cur.rel)
        if d == Decision.APAGAR:
            self.badge.setText("APAGAR")
            self.badge.setStyleSheet(f"font-size: 20pt; font-weight: bold; padding: 4px 14px; color: white; background: {RED};")
            self.image.setStyleSheet(f"color: #BBBBBB; font-size: 16pt; border: 6px solid {RED};")
        elif d == Decision.MANTER:
            self.badge.setText("MANTER")
            self.badge.setStyleSheet(f"font-size: 20pt; font-weight: bold; padding: 4px 14px; color: white; background: {GREEN};")
            self.image.setStyleSheet("color: #BBBBBB; font-size: 16pt; border: none;")
        else:
            self.badge.setText("")
            self.badge.setStyleSheet("background: transparent;")
            self.image.setStyleSheet("color: #BBBBBB; font-size: 16pt; border: none;")
        self.loader.request(cur)
        near = {cur.rel}
        for j in (s.index + 1, s.index - 1):
            if 0 <= j < s.total:
                self.loader.prefetch(s.photos[j])
                near.add(s.photos[j].rel)
        self.loader.keep_only(near)

    def _on_ready(self, rel: str, qimg) -> None:
        cur = self.session.current
        if cur is None or cur.rel != rel:
            return
        self.session.mark_shown(rel)
        if qimg is None:
            self._pix = None
            self.image.setPixmap(QPixmap())
            self.image.setText("Não foi possível abrir esta foto\n(pode estar corrompida — dá para marcar normalmente)")
        else:
            self._pix = QPixmap.fromImage(qimg)
            self._fit()

    def _fit(self) -> None:
        if self._pix is not None:
            self.image.setPixmap(self._pix.scaled(self.image.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        self._fit()

    # ---------- teclas ----------
    def keyPressEvent(self, e) -> None:
        k = e.key()
        if e.isAutoRepeat() and k in NO_REPEAT:
            return  # segurar a tecla não passa fotos sem a pessoa ver
        cur = self.session.current
        if k in (Qt.Key_1, Qt.Key_2) and (cur is None or cur.rel not in self.session.shown):
            return  # ainda carregando: não dá para decidir sem ver
        if k == Qt.Key_1:
            self.decide(Decision.MANTER)
        elif k == Qt.Key_2:
            self.decide(Decision.APAGAR)
        elif k == Qt.Key_Right:
            self.session.next()
            self.show_current()
        elif k == Qt.Key_Left:
            self.session.prev()
            self.show_current()
        elif k == Qt.Key_F:
            self.finalize()
        elif k == Qt.Key_Escape:
            self.loader.shutdown()
            self.closed.emit()
        else:
            super().keyPressEvent(e)

    def decide(self, d: Decision) -> None:
        s = self.session
        if s.current is None:
            return
        was_last = s.index == s.total - 1
        s.decide(d)
        self.show_current()
        if was_last:
            self.finalize()

    def finalize(self) -> None:
        self.session.finalize_current()
        rep = confirm_and_remove(self, self.root, self.session.deletable(), self.read_only,
                                 here={p.rel for p in self.session.photos})
        if rep is None:
            self.show_current()
            return
        self.session.apply_deleted(rep.trashed + rep.moved)
        self.deleted.emit(rep)
        self.loader.shutdown()
        self.back_to_panel.emit()
