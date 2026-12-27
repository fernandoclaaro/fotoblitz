"""Painel da pasta: total, Revisar agora / Analisar, progresso e grupos."""
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QGridLayout, QHBoxLayout, QLabel, QProgressBar, QPushButton,
                               QVBoxLayout, QWidget)

from fotoblitz.core.models import PREMARKED, Group, Photo
from fotoblitz.core.state import FolderState
from fotoblitz.ui.style import fmt_int, fotos

GROUP_LABELS = {
    Group.SEM_PESSOA: "Sem pessoa",
    Group.DUVIDOSA: "Duvidosas (só pé, mão…)",
    Group.BORRADA: "Borradas ou escuras",
    Group.PRINT: "Prints de tela",
    Group.PARECIDAS: "Parecidas (rajada)",
}


class PanelView(QWidget):
    review_all = Signal()
    review_group = Signal(object)  # Group
    analyze = Signal()
    separate_duplicates = Signal()
    change_folder = Signal()
    finish = Signal()

    def __init__(self, root: Path, photos: list[Photo], state: FolderState, read_only: bool = False, parent=None):
        super().__init__(parent)
        self.root, self.photos, self.state, self.read_only = Path(root), photos, state, read_only
        lay = QVBoxLayout(self)
        lay.setContentsMargins(60, 40, 60, 40)
        lay.setSpacing(12)

        self.title = QLabel(f"{self.root.name or self.root}  —  {fotos(len(photos))}")
        self.title.setObjectName("title")
        path = QLabel(str(self.root))
        path.setObjectName("subtitle")
        self.notice = QLabel("")
        self.notice.setObjectName("notice")
        self.notice.setWordWrap(True)
        self.notice.setVisible(False)
        if read_only:
            self.show_notice("Esta pasta é somente leitura: dá para ver as fotos, mas não apagar nem mover.")

        actions = QHBoxLayout()
        self.btn_review = QPushButton("Revisar agora (todas)")
        self.btn_review.setObjectName("primary")
        self.btn_analyze = QPushButton("Analisar")
        self.btn_analyze.setToolTip("Separa repetidas, parecidas, sem pessoa, borradas e prints. Roda no seu PC, sem internet.")
        self.btn_review.clicked.connect(self.review_all)
        self.btn_analyze.clicked.connect(self.analyze)
        for b in (self.btn_review, self.btn_analyze):
            b.setCursor(Qt.PointingHandCursor)
            actions.addWidget(b)
        actions.addStretch(1)

        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setTextVisible(False)
        self.bar_label = QLabel("")
        self.bar_label.setObjectName("subtitle")
        self.bar.setVisible(False)
        self.bar_label.setVisible(False)

        grid = self.grid = QGridLayout()
        grid.setSpacing(12)
        self.cards: dict[Group, QPushButton] = {}
        for i, (g, label) in enumerate(GROUP_LABELS.items()):
            b = QPushButton(label)
            b.setObjectName("card")
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, g=g: self.review_group.emit(g))
            b.setVisible(False)
            grid.addWidget(b, i // 2, i % 2)
            self.cards[g] = b

        bottom = QHBoxLayout()
        self.btn_repetidas = QPushButton("Separar repetidas")
        self.btn_repetidas.setToolTip("Move as cópias idênticas para a pasta 'Repetidas'. Nada é apagado.")
        self.btn_repetidas.clicked.connect(self.separate_duplicates)
        self.btn_repetidas.setVisible(not read_only)
        btn_change = QPushButton("Trocar de pasta")
        btn_change.clicked.connect(self.change_folder)
        btn_finish = QPushButton("Encerrar")
        btn_finish.clicked.connect(self.finish)
        bottom.addWidget(self.btn_repetidas)
        bottom.addStretch(1)
        bottom.addWidget(btn_change)
        bottom.addWidget(btn_finish)

        lay.addWidget(self.title)
        lay.addWidget(path)
        lay.addWidget(self.notice)
        lay.addSpacing(12)
        lay.addLayout(actions)
        lay.addWidget(self.bar_label)
        lay.addWidget(self.bar)
        lay.addSpacing(8)
        lay.addLayout(grid)
        lay.addStretch(1)
        lay.addLayout(bottom)

    def show_notice(self, text: str) -> None:
        self.notice.setText(text)
        self.notice.setVisible(bool(text))

    def set_total(self, n: int) -> None:
        self.title.setText(f"{self.root.name or self.root}  —  {fotos(n)}")

    def set_progress(self, done: int, total: int) -> None:
        pct = int(done * 100 / total) if total else 100
        self.bar.setValue(pct)
        self.bar.setVisible(True)
        self.bar_label.setVisible(True)
        if done >= total:
            self.bar_label.setText(f"Análise concluída ({fotos(total)})")
            self.btn_analyze.setEnabled(False)
        else:
            self.bar_label.setText(f"Analisando… {fmt_int(done)} / {fmt_int(total)}  (pode ir revisando enquanto isso)")
            self.btn_analyze.setEnabled(False)

    def set_partial(self, done: int, total: int) -> None:
        """Análise começada antes e parada (programa fechado no meio, fotos novas)."""
        self.bar.setValue(int(done * 100 / total) if total else 0)
        self.bar.setVisible(True)
        self.bar_label.setVisible(True)
        self.bar_label.setText(f"Análise parcial ({fmt_int(done)} / {fmt_int(total)}). Clique em Analisar para continuar.")
        self.btn_analyze.setEnabled(True)
        self.btn_analyze.setText("Continuar análise")

    def refresh_groups(self, groups: dict) -> None:
        for g, b in self.cards.items():
            n = len(groups.get(g, []))
            hint = "   ·   já marcadas para apagar" if g in PREMARKED else ""
            b.setText(f"{GROUP_LABELS[g]}\n{fotos(n)}{hint}")
            b.setVisible(n > 0)
        # reorganiza só os visíveis em 2 colunas, sem buracos
        visible = [b for b in self.cards.values() if not b.isHidden()]
        for b in self.cards.values():
            self.grid.removeWidget(b)
        for i, b in enumerate(visible):
            self.grid.addWidget(b, i // 2, i % 2)
        for b in self.cards.values():
            if b.isHidden():
                self.grid.addWidget(b, 99, 0)
