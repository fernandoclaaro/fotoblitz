"""Tela inicial: escolher a pasta (ou uma recente) e perguntar das subpastas."""
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QFileDialog, QLabel, QListWidget, QListWidgetItem, QMessageBox,
                               QPushButton, QVBoxLayout, QWidget)

from fotoblitz import config
from fotoblitz.core.scan import count_subfolder_photos, scan_folder
from fotoblitz.ui.style import fotos


class StartView(QWidget):
    folder_chosen = Signal(Path, bool)  # pasta, incluir subpastas

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(80, 60, 80, 60)
        lay.setSpacing(14)
        title = QLabel("⚡ FotoBlitz")
        title.setObjectName("title")
        sub = QLabel("Revise milhares de fotos em minutos: 1 mantém, 2 apaga.")
        sub.setObjectName("subtitle")
        self.btn = QPushButton("Escolher pasta")
        self.btn.setObjectName("primary")
        self.btn.setCursor(Qt.PointingHandCursor)
        self.btn.clicked.connect(self.choose_folder)
        self.recent_label = QLabel("Abertas recentemente")
        self.recent_label.setObjectName("subtitle")
        self.recent = QListWidget()
        self.recent.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.recent.setTextElideMode(Qt.ElideMiddle)
        self.recent.setCursor(Qt.PointingHandCursor)
        self.recent.itemActivated.connect(lambda it: self.open_folder(Path(it.data(Qt.UserRole))))
        self.recent.itemClicked.connect(lambda it: self.open_folder(Path(it.data(Qt.UserRole))))
        for w in (title, sub):
            lay.addWidget(w)
        lay.addSpacing(16)
        lay.addWidget(self.btn, alignment=Qt.AlignLeft)
        lay.addSpacing(16)
        lay.addWidget(self.recent_label)
        lay.addWidget(self.recent, 1)
        self.refresh_recent()

    def refresh_recent(self) -> None:
        self.recent.clear()
        rec = [r for r in config.load()["recentes"] if Path(r).is_dir()]
        for r in rec:
            it = QListWidgetItem(f"{Path(r).name}    —    {r}")
            it.setData(Qt.UserRole, r)
            self.recent.addItem(it)
        self.recent_label.setVisible(bool(rec))
        self.recent.setVisible(bool(rec))

    def choose_folder(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Escolha a pasta com as fotos")
        if path:
            self.open_folder(Path(path))

    def open_folder(self, root: Path) -> None:
        if not root.is_dir():
            QMessageBox.information(self, "FotoBlitz", "Esta pasta não existe mais.")
            self.refresh_recent()
            return
        n_sub, m_sub = count_subfolder_photos(root)
        include = False
        if n_sub:
            txt = (f"Incluir subpastas? (achei mais {fotos(n_sub)} em {m_sub} "
                   f"subpasta{'' if m_sub == 1 else 's'})")
            include = QMessageBox.question(self, "FotoBlitz", txt) == QMessageBox.Yes
        has_photos = bool(scan_folder(root, False)) or (include and n_sub)
        if not has_photos:
            QMessageBox.information(self, "FotoBlitz", "Nenhuma foto encontrada nesta pasta.")
            return
        self.folder_chosen.emit(root, include)
