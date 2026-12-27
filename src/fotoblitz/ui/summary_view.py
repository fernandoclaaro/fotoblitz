"""Tela final com o resumo."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from fotoblitz.ui.style import fmt_int, fmt_mb


class SummaryView(QWidget):
    new_folder = Signal()
    quit = Signal()

    def __init__(self, stats: dict, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(80, 60, 80, 60)
        lay.setSpacing(16)
        title = QLabel("Pronto! ⚡")
        title.setObjectName("title")
        lines = [
            f"Fotos revisadas: <b>{fmt_int(stats.get('revisadas', 0))}</b>",
            f"Mantidas: <b>{fmt_int(stats.get('mantidas', 0))}</b>",
        ]
        if stats.get("apagadas"):
            lines.append(f"Mandadas para a Lixeira: <b>{fmt_int(stats['apagadas'])}</b>")
        if stats.get("movidas"):
            lines.append(f"Movidas para a pasta <b>FotoBlitz - Apagadas</b>: <b>{fmt_int(stats['movidas'])}</b> "
                         "(apague essa pasta quando quiser)")
        if not stats.get("apagadas") and not stats.get("movidas"):
            lines.append("Nenhuma foto foi apagada.")
        lines.append(f"Espaço liberado: <b>{fmt_mb(stats.get('bytes', 0))}</b>")
        if stats.get("repetidas"):
            lines.append(f"Repetidas separadas na pasta <b>Repetidas</b>: <b>{fmt_int(stats['repetidas'])}</b> (nada foi apagado)")
        if stats.get("apagadas"):
            lines.append("<br><span style='color:#FFB300'>Esvazie a Lixeira para liberar o espaço de verdade.</span>")
        self.body = QLabel("<br>".join(lines))
        self.body.setTextFormat(Qt.RichText)
        self.body.setWordWrap(True)
        self.body.setStyleSheet("font-size: 14pt;")
        buttons = QHBoxLayout()
        b1 = QPushButton("Escolher outra pasta")
        b1.setObjectName("primary")
        b2 = QPushButton("Fechar")
        b1.clicked.connect(self.new_folder)
        b2.clicked.connect(self.quit)
        buttons.addWidget(b1)
        buttons.addWidget(b2)
        buttons.addStretch(1)
        lay.addWidget(title)
        lay.addWidget(self.body)
        lay.addStretch(1)
        lay.addLayout(buttons)
