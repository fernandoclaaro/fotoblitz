"""Janela principal e navegação: início → painel → revisão/parecidas → resumo."""
import hashlib
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMainWindow, QMessageBox, QStackedWidget

from fotoblitz import __version__, config
from fotoblitz.analysis.duplicates import find_duplicates, move_duplicates
from fotoblitz.analysis.runner import AnalysisRunner, groups_from_state, similar_groups
from fotoblitz.core.models import PREMARKED, Decision, Group
from fotoblitz.core.scan import scan_folder
from fotoblitz.core.state import FolderState
from fotoblitz.review.session import ReviewSession
from fotoblitz.ui.panel_view import GROUP_LABELS, PanelView
from fotoblitz.ui.review_view import ReviewView
from fotoblitz.ui.similar_view import SimilarView
from fotoblitz.ui.start_view import StartView
from fotoblitz.ui.style import STYLESHEET, fmt_int, fmt_mb, fotos
from fotoblitz.ui.summary_view import SummaryView


def default_detector():
    """Carrega o detector de pessoas se o modelo existir (no instalador ele sempre vem)."""
    from fotoblitz.analysis.people import PeopleDetector, model_path

    p = model_path()
    return PeopleDetector(p) if p else None


def is_writable(folder: Path) -> bool:
    try:
        with tempfile.TemporaryFile(dir=folder):
            return True
    except OSError:
        return False


def icon_path() -> Path | None:
    here = Path(__file__).resolve().parents[1] / "assets" / "icon.ico"
    cands = [Path(getattr(sys, "_MEIPASS", "")) / "assets" / "icon.ico", here]
    return next((p for p in cands if p.is_file()), None)


class MainWindow(QMainWindow):
    def __init__(self, detector_factory=default_detector):
        super().__init__()
        self.setWindowTitle(f"FotoBlitz {__version__}")
        ic = icon_path()
        if ic:
            self.setWindowIcon(QIcon(str(ic)))
        self.resize(1100, 760)
        self.detector_factory = detector_factory
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)
        self.start_view = StartView()
        self.start_view.folder_chosen.connect(self.open_folder)
        self.stack.addWidget(self.start_view)
        self.runner = AnalysisRunner()
        self.runner.progress.connect(self._on_progress)
        self.runner.finished.connect(self._on_analysis_done)
        self.root: Path | None = None
        self.photos = []
        self.state: FolderState | None = None
        self.panel: PanelView | None = None
        self.read_only = False
        self.include_sub = False
        self.stats = {"revisadas": 0, "mantidas": 0, "apagadas": 0, "movidas": 0, "bytes": 0,
                      "repetidas": 0, "movidas_para": None}
        self._last_refresh = 0
        self._view = None
        self._was_maximized = False

    # ---------- pasta e painel ----------
    def open_folder(self, root: Path, include_sub: bool) -> None:
        self.runner.stop()
        self.runner.wait()
        self.root, self.include_sub = Path(root), include_sub
        self.read_only = not is_writable(self.root)
        state_dir = None
        if self.read_only:
            key = hashlib.sha1(str(self.root).lower().encode()).hexdigest()[:16]
            state_dir = config.config_dir() / "pastas" / key
        self.state = FolderState.open(self.root, state_dir)
        self.photos = scan_folder(self.root, include_sub)
        self.state.reconcile(self.photos)
        config.add_recent(self.root)
        self.show_panel()

    def show_panel(self) -> None:
        if self.panel is not None:
            self.stack.removeWidget(self.panel)
            self.panel.deleteLater()
        self.photos = [p for p in self.photos if p.path.exists()]
        self.panel = PanelView(self.root, self.photos, self.state, self.read_only)
        self.panel.review_all.connect(self.review_all)
        self.panel.review_group.connect(self.review_group)
        self.panel.analyze.connect(self.start_analysis)
        self.panel.separate_duplicates.connect(self.separate_duplicates)
        self.panel.change_folder.connect(self.change_folder)
        self.panel.finish.connect(self.show_summary)
        self.stack.addWidget(self.panel)
        self.stack.setCurrentWidget(self.panel)
        self._refresh_groups()
        analyzed = sum(1 for p in self.photos if self.state.analysis_get(p) is not None)
        if self.runner.running:
            self.panel.set_progress(analyzed, len(self.photos))
        elif analyzed and analyzed < len(self.photos):
            self.panel.set_partial(analyzed, len(self.photos))
        elif analyzed and analyzed == len(self.photos):
            self.panel.set_progress(analyzed, analyzed)

    def change_folder(self) -> None:
        self.runner.stop()
        self.stats = {k: (None if k == "movidas_para" else 0) for k in self.stats}
        self.start_view.refresh_recent()
        self.stack.setCurrentWidget(self.start_view)

    # ---------- análise ----------
    def start_analysis(self) -> None:
        if self.runner.running:
            return
        if self.runner.detector is None:
            try:
                self.runner.detector = self.detector_factory()
            except Exception:
                self.runner.detector = None
        self.runner.start(self.root, self.photos, self.state)

    def _on_progress(self, done: int, total: int) -> None:
        if self.panel is not None:
            self.panel.set_progress(done, total)
        if done - self._last_refresh >= 25:
            self._last_refresh = done
            self._refresh_groups()

    def _on_analysis_done(self) -> None:
        self._last_refresh = 0
        self._refresh_groups()

    def _refresh_groups(self) -> None:
        if self.panel is not None and self.state is not None:
            self.panel.refresh_groups(groups_from_state(self.photos, self.state))

    # ---------- revisão ----------
    def _show(self, view) -> None:
        if self._view is not None:
            self.stack.removeWidget(self._view)
            self._view.deleteLater()
        self._view = view
        self.stack.addWidget(view)
        self.stack.setCurrentWidget(view)

    def _enter_fullscreen(self, view) -> None:
        self._was_maximized = self.isMaximized()
        self._show(view)
        self.showFullScreen()
        view.setFocus()

    def _leave_review(self) -> None:
        if self.isFullScreen():
            self.showMaximized() if self._was_maximized else self.showNormal()
        self.show_panel()
        if self._view is not None:
            self.stack.removeWidget(self._view)
            self._view.deleteLater()
            self._view = None

    def _wire(self, view) -> None:
        view.closed.connect(self._leave_review)
        view.back_to_panel.connect(self._leave_review)
        view.deleted.connect(self._on_deleted)

    def review_all(self) -> None:
        s = ReviewSession(self.photos, self.state, premark=False, universe=self.photos)
        v = ReviewView(s, self.root, self.read_only, title="Todas as fotos")
        self._wire(v)
        self._enter_fullscreen(v)
        v.start()

    def review_group(self, group) -> None:
        if group == Group.PARECIDAS:
            groups = similar_groups(self.photos, self.state)
            v = SimilarView(groups, self.state, self.root, self.photos, self.read_only)
            self._wire(v)
            v.done.connect(self._leave_review)
            self._enter_fullscreen(v)
            v.start()
            return
        photos = groups_from_state(self.photos, self.state).get(group, [])
        s = ReviewSession(photos, self.state, premark=group in PREMARKED, universe=self.photos)
        v = ReviewView(s, self.root, self.read_only, title=GROUP_LABELS.get(group, ""))
        self._wire(v)
        self._enter_fullscreen(v)
        v.start()

    def _on_deleted(self, rep) -> None:
        self.stats["apagadas"] += len(rep.trashed)
        self.stats["movidas"] += len(rep.moved)
        self.stats["bytes"] += rep.bytes
        if rep.moved_to:
            self.stats["movidas_para"] = rep.moved_to
        gone = set(rep.trashed) | set(rep.moved)
        self.photos = [p for p in self.photos if p.rel not in gone]

    # ---------- repetidas ----------
    def separate_duplicates(self) -> None:
        if self.read_only:
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            groups = find_duplicates(self.photos)
        finally:
            QApplication.restoreOverrideCursor()
        extras = [p for g in groups for p in g.extras]
        if not extras:
            QMessageBox.information(self, "FotoBlitz", "Nenhuma foto repetida encontrada.")
            return
        size = sum(p.size for p in extras)
        n = len(extras)
        txt = (f"Achei {fmt_int(n)} repetida{'' if n == 1 else 's'} ({fmt_mb(size)}). "
               "Mover cópias para a pasta 'Repetidas'? Nada será apagado.")
        if QMessageBox.question(self, "FotoBlitz", txt) != QMessageBox.Yes:
            return
        moved = move_duplicates(self.root, groups)
        self.stats["repetidas"] += moved
        self.photos = scan_folder(self.root, self.include_sub)
        QMessageBox.information(self, "FotoBlitz",
                                f"{fotos(moved)} movidas para a pasta 'Repetidas'. Ficou 1 de cada no lugar.")
        self.show_panel()

    # ---------- resumo ----------
    def show_summary(self) -> None:
        self.runner.stop()
        ds = self.state.decisions if self.state else {}
        self.stats["mantidas"] = sum(1 for d in ds.values() if d == Decision.MANTER)
        self.stats["revisadas"] = sum(1 for d in ds.values() if d in (Decision.MANTER, Decision.APAGAR, Decision.APAGADA))
        v = SummaryView(self.stats)
        v.new_folder.connect(self.change_folder)
        v.quit.connect(self.close)
        self._show(v)

    def closeEvent(self, e) -> None:
        self.runner.stop()
        self.runner.wait(5000)
        super().closeEvent(e)


def run() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("FotoBlitz")
    app.setStyle("Fusion")
    app.setStyleSheet(STYLESHEET)
    w = MainWindow()
    w.show()
    return app.exec()
