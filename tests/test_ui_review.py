from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox

from fotoblitz import config
from fotoblitz.core.models import Decision
from fotoblitz.core.scan import scan_folder
from fotoblitz.core.state import FolderState
from fotoblitz.core.trash import DeleteReport
from fotoblitz.review.session import ReviewSession
from fotoblitz.ui import review_view, similar_view
from fotoblitz.ui.review_view import ReviewView
from fotoblitz.ui.similar_view import SimilarView
from fotoblitz.ui.summary_view import SummaryView


@pytest.fixture
def three(tmp_path, make_image):
    for i, c in enumerate([(200, 0, 0), (0, 200, 0), (0, 0, 200)]):
        make_image(tmp_path / f"f{i}.jpg", size=(64, 48), color=c)
    photos = scan_folder(tmp_path, False)
    return tmp_path, photos, FolderState.open(tmp_path)


@pytest.fixture
def fake_remove(monkeypatch):
    calls = []

    def fake(root, photos, use_trash=None):
        calls.append([p.rel for p in photos])
        return DeleteReport(trashed=[p.rel for p in photos], bytes=sum(p.size for p in photos))

    monkeypatch.setattr(review_view, "remove_photos", fake)
    monkeypatch.setattr(review_view, "has_recycle_bin", lambda p: True)
    return calls


def answer(monkeypatch, yes=True):
    asked = []
    monkeypatch.setattr(QMessageBox, "question", lambda parent, t, text, *a, **k: (asked.append(text), QMessageBox.Yes if yes else QMessageBox.No)[1])
    monkeypatch.setattr(QMessageBox, "information", lambda parent, t, text, *a, **k: asked.append(text))
    return asked


def shown(qtbot, v):
    qtbot.waitUntil(lambda: v.session.current is None or v.session.current.rel in v.session.shown, timeout=5000)


def press(qtbot, v, key):
    shown(qtbot, v)
    qtbot.keyClick(v, key)


def make_view(qtbot, root, photos, state, premark=False):
    s = ReviewSession(photos, state, premark=premark, universe=photos)
    v = ReviewView(s, root)
    qtbot.addWidget(v)
    v.start()
    return v, s


def test_keys_decide(three, qtbot, monkeypatch, fake_remove):
    root, photos, state = three
    answer(monkeypatch, yes=False)
    v, s = make_view(qtbot, root, photos, state)
    for k in (Qt.Key_2, Qt.Key_2, Qt.Key_1):
        press(qtbot, v, k)
    assert s.counts() == {"manter": 1, "apagar": 2, "vistas": 3}
    assert fake_remove == []  # respondeu "Não" no fim da lista


def test_f_sends_exactly_marked(three, qtbot, monkeypatch, fake_remove):
    root, photos, state = three
    asked = answer(monkeypatch, yes=True)
    v, s = make_view(qtbot, root, photos, state)
    press(qtbot, v, Qt.Key_2)
    press(qtbot, v, Qt.Key_2)
    with qtbot.waitSignal(v.back_to_panel):
        press(qtbot, v, Qt.Key_F)
    assert fake_remove == [["f0.jpg", "f1.jpg"]]
    assert "Mandar 2 fotos" in asked[0] and "Lixeira" in asked[0]
    assert FolderState.open(root).decisions["f0.jpg"] == Decision.APAGADA


def test_premarked_only_seen_go(three, qtbot, monkeypatch, fake_remove):
    root, photos, state = three
    answer(monkeypatch, yes=True)
    v, s = make_view(qtbot, root, photos, state, premark=True)
    press(qtbot, v, Qt.Key_Right)
    press(qtbot, v, Qt.Key_F)
    assert fake_remove == [["f0.jpg", "f1.jpg"]]


def test_premark_notice_once(three, qtbot, monkeypatch, fake_remove):
    root, photos, state = three
    asked = answer(monkeypatch)
    make_view(qtbot, root, photos, state, premark=True)
    make_view(qtbot, root, photos, FolderState.open(root), premark=True)
    notices = [a for a in asked if "já vêm marcadas para apagar" in a]
    assert notices == ["Estas fotos já vêm marcadas para apagar. Aperte 1 para salvar as que quiser manter."]
    assert config.premark_notice_seen()


def test_no_trash_message(three, qtbot, monkeypatch, fake_remove):
    root, photos, state = three
    monkeypatch.setattr(review_view, "has_recycle_bin", lambda p: False)
    asked = answer(monkeypatch, yes=False)
    v, s = make_view(qtbot, root, photos, state)
    press(qtbot, v, Qt.Key_2)
    press(qtbot, v, Qt.Key_F)
    assert "não tem Lixeira" in asked[0] and "FotoBlitz - Apagadas" in asked[0]


def test_esc_emits_closed(three, qtbot, monkeypatch):
    root, photos, state = three
    answer(monkeypatch)
    v, s = make_view(qtbot, root, photos, state)
    with qtbot.waitSignal(v.closed):
        qtbot.keyClick(v, Qt.Key_Escape)


def test_corrupt_photo_shows_warning(tmp_path, qtbot, monkeypatch):
    (tmp_path / "bad.jpg").write_text("x")
    answer(monkeypatch)
    photos = scan_folder(tmp_path, False)
    v, s = make_view(qtbot, tmp_path, photos, FolderState.open(tmp_path))
    qtbot.waitUntil(lambda: "Não foi possível abrir esta foto" in v.image.text(), timeout=5000)
    assert "1 / 1" in v.top.text()


def test_similar_defaults_and_toggle(three, qtbot, monkeypatch, fake_remove):
    root, photos, state = three
    answer(monkeypatch)
    base = {"brilho": 100.0, "print": False, "phash": None, "ts": 0.0}
    for p, n in zip(photos, (50.0, 900.0, 10.0)):
        state.analysis_put(p, {**base, "nitidez": n})
    v = SimilarView([photos], state, root, universe=photos)
    qtbot.addWidget(v)
    v.start()
    assert [v.choice[p.rel] for p in photos] == [Decision.APAGAR, Decision.MANTER, Decision.APAGAR]
    v.toggle(photos[0])
    qtbot.waitUntil(lambda: len(v.shown) == 3, timeout=5000)
    with qtbot.waitSignal(v.done):
        qtbot.keyClick(v, Qt.Key_Return)
    st = FolderState.open(root).decisions
    assert st == {"f0.jpg": Decision.MANTER, "f1.jpg": Decision.MANTER, "f2.jpg": Decision.APAGAR}


def test_summary_texts(qtbot):
    v = SummaryView({"revisadas": 120, "mantidas": 80, "apagadas": 40, "movidas": 0, "bytes": 150 * 1024 * 1024,
                     "repetidas": 7, "movidas_para": None})
    qtbot.addWidget(v)
    text = v.body.text()
    assert "120" in text and "80" in text and "40" in text and "150 MB" in text and "7" in text
    assert "Esvazie a Lixeira" in text


def no_loading(monkeypatch):
    from fotoblitz.ui.images import ImageLoader
    monkeypatch.setattr(ImageLoader, "request", lambda self, photo: None)
    monkeypatch.setattr(ImageLoader, "prefetch", lambda self, photo: None)


def test_keys_ignored_while_photo_loading(three, qtbot, monkeypatch, fake_remove):
    root, photos, state = three
    answer(monkeypatch)
    no_loading(monkeypatch)
    v, s = make_view(qtbot, root, photos, state, premark=True)
    qtbot.keyClick(v, Qt.Key_2)
    qtbot.keyClick(v, Qt.Key_Right)
    qtbot.keyClick(v, Qt.Key_F)
    assert FolderState.open(root).decisions == {} and fake_remove == []


def test_autorepeat_does_not_advance(three, qtbot, monkeypatch, fake_remove):
    from PySide6.QtCore import QEvent
    from PySide6.QtGui import QKeyEvent
    from PySide6.QtWidgets import QApplication
    root, photos, state = three
    answer(monkeypatch)
    v, s = make_view(qtbot, root, photos, state, premark=True)
    shown(qtbot, v)
    QApplication.sendEvent(v, QKeyEvent(QEvent.KeyPress, Qt.Key_Right, Qt.NoModifier, "", True))
    assert s.index == 0 and FolderState.open(root).decisions == {}


def test_similar_esc_before_load_commits_nothing(three, qtbot, monkeypatch):
    root, photos, state = three
    answer(monkeypatch)
    no_loading(monkeypatch)
    v = SimilarView([photos], state, root, universe=photos)
    qtbot.addWidget(v)
    v.start()
    with qtbot.waitSignal(v.closed):
        qtbot.keyClick(v, Qt.Key_Escape)
    assert FolderState.open(root).decisions == {}


def test_f_dialog_says_whole_folder(three, qtbot, monkeypatch, fake_remove):
    root, photos, state = three
    asked = answer(monkeypatch, yes=False)
    state.set_decision("f2.jpg", Decision.APAGAR)  # marcada em outro grupo
    s = ReviewSession(photos[:1], state, premark=False, universe=photos)
    v = ReviewView(s, root)
    qtbot.addWidget(v)
    v.start()
    press(qtbot, v, Qt.Key_2)  # última foto do grupo -> finalizar
    assert "Mandar 2 fotos" in asked[0]
    assert "1 desta tela" in asked[0] and "1 de outros grupos" in asked[0]


def test_bin_too_small_moves_instead(three, qtbot, monkeypatch):
    root, photos, state = three
    calls = []
    monkeypatch.setattr(review_view, "remove_photos", lambda r, ph, use_trash=None: (calls.append(use_trash), DeleteReport(moved=[p.rel for p in ph]))[1])
    monkeypatch.setattr(review_view, "has_recycle_bin", lambda p: True)
    monkeypatch.setattr(review_view, "recycle_bin_fits", lambda p, n: False)
    asked = answer(monkeypatch, yes=True)
    v, s = make_view(qtbot, root, photos, state)
    press(qtbot, v, Qt.Key_2)
    press(qtbot, v, Qt.Key_F)
    assert calls == [False] and "FotoBlitz - Apagadas" in asked[0] and "Lixeira deste disco" in asked[0]
