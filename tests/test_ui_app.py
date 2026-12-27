from fotoblitz.ui.app import MainWindow
from fotoblitz.ui.panel_view import PanelView
from fotoblitz.ui.start_view import StartView


def test_open_folder_goes_to_panel(tmp_path, make_image, qtbot):
    for i in range(3):
        make_image(tmp_path / f"f{i}.jpg", size=(64, 48))
    w = MainWindow()
    qtbot.addWidget(w)
    assert isinstance(w.stack.currentWidget(), StartView)
    w.open_folder(tmp_path, False)
    assert isinstance(w.stack.currentWidget(), PanelView)
    assert len(w.photos) == 3 and not w.read_only


def test_analysis_updates_panel(tmp_path, make_image, qtbot):
    for i in range(3):
        make_image(tmp_path / f"f{i}.jpg", size=(64, 48))
    w = MainWindow(detector_factory=lambda: None)
    qtbot.addWidget(w)
    w.open_folder(tmp_path, False)
    with qtbot.waitSignal(w.runner.finished, timeout=20000):
        w.start_analysis()
    assert w.panel.bar.value() == 100
    assert w.panel.cards  # cartões montados


from PySide6.QtWidgets import QMessageBox

from fotoblitz.core.models import Decision, Group
from fotoblitz.core.trash import DeleteReport
from fotoblitz.ui import review_view
from fotoblitz.ui.review_view import ReviewView
from fotoblitz.ui.similar_view import SimilarView
from fotoblitz.ui.summary_view import SummaryView


def opened(tmp_path, make_image, qtbot, n=3):
    for i in range(n):
        make_image(tmp_path / f"f{i}.jpg", size=(64, 48), color=(i * 40, 0, 0))
    w = MainWindow(detector_factory=lambda: None)
    qtbot.addWidget(w)
    w.open_folder(tmp_path, False)
    return w


def test_review_all_without_premark(tmp_path, make_image, qtbot, monkeypatch):
    w = opened(tmp_path, make_image, qtbot)
    w.review_all()
    v = w.stack.currentWidget()
    assert isinstance(v, ReviewView) and v.session.premark is False and v.session.total == 3
    v.closed.emit()
    assert w.stack.currentWidget() is w.panel


def test_review_group_premarked(tmp_path, make_image, qtbot, monkeypatch):
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: None)
    w = opened(tmp_path, make_image, qtbot)
    base = {"nitidez": 500.0, "brilho": 100.0, "print": False, "phash": None, "ts": 0.0}
    w.state.analysis_put(w.photos[0], {**base, "pessoa": "sem_pessoa"})
    w.review_group(Group.SEM_PESSOA)
    v = w.stack.currentWidget()
    assert isinstance(v, ReviewView) and v.session.premark and v.session.total == 1


def test_parecidas_open_similar_view(tmp_path, make_image, qtbot):
    w = opened(tmp_path, make_image, qtbot)
    base = {"nitidez": 500.0, "brilho": 100.0, "print": False, "pessoa": "pessoa"}
    w.state.analysis_put(w.photos[0], {**base, "phash": "ffffffffffffffff", "ts": 0.0})
    w.state.analysis_put(w.photos[1], {**base, "phash": "ffffffffffffffff", "ts": 1.0})
    w.review_group(Group.PARECIDAS)
    assert isinstance(w.stack.currentWidget(), SimilarView)


def test_deleted_report_feeds_summary(tmp_path, make_image, qtbot):
    w = opened(tmp_path, make_image, qtbot)
    w.state.set_decision("f0.jpg", Decision.MANTER)
    w.state.set_decision("f1.jpg", Decision.APAGADA)
    w._on_deleted(DeleteReport(trashed=["f1.jpg"], bytes=2048))
    w.show_summary()
    v = w.stack.currentWidget()
    assert isinstance(v, SummaryView)
    assert w.stats["apagadas"] == 1 and w.stats["mantidas"] == 1 and w.stats["revisadas"] == 2


def test_separate_duplicates_moves_and_counts(tmp_path, qtbot, monkeypatch):
    (tmp_path / "a.jpg").write_bytes(b"same")
    (tmp_path / "a (2).jpg").write_bytes(b"same")
    asked = []
    monkeypatch.setattr(QMessageBox, "question", lambda p, t, text, *a, **k: (asked.append(text), QMessageBox.Yes)[1])
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: None)
    w = MainWindow(detector_factory=lambda: None)
    qtbot.addWidget(w)
    w.open_folder(tmp_path, False)
    w.separate_duplicates()
    assert "Achei 1 repetida" in asked[0] and "Nada será apagado" in asked[0]
    assert (tmp_path / "Repetidas" / "a (2).jpg").exists() and (tmp_path / "a.jpg").exists()
    assert w.stats["repetidas"] == 1 and len(w.photos) == 1


def test_reopen_with_partial_analysis_can_resume(tmp_path, make_image, qtbot):
    w = opened(tmp_path, make_image, qtbot)
    base = {"nitidez": 500.0, "brilho": 100.0, "print": False, "phash": None, "ts": 0.0, "pessoa": "pessoa"}
    w.state.analysis_put(w.photos[0], base)
    w.show_panel()
    assert w.panel.btn_analyze.isEnabled()
    assert "parcial" in w.panel.bar_label.text().lower()
