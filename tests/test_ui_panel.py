from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QMessageBox

from fotoblitz.core.models import Group
from fotoblitz.core.scan import scan_folder
from fotoblitz.core.state import FolderState
from fotoblitz.ui.panel_view import PanelView
from fotoblitz.ui.start_view import StartView


def folder(tmp_path, make_image, n=3):
    for i in range(n):
        make_image(tmp_path / f"f{i}.jpg", size=(64, 48))
    return scan_folder(tmp_path, False)


def test_panel_title_counts(tmp_path, make_image, qtbot):
    photos = folder(tmp_path, make_image)
    v = PanelView(tmp_path, photos, FolderState.open(tmp_path))
    qtbot.addWidget(v)
    assert "3 fotos" in v.title.text()


def test_panel_progress(tmp_path, make_image, qtbot):
    photos = folder(tmp_path, make_image)
    v = PanelView(tmp_path, photos, FolderState.open(tmp_path))
    qtbot.addWidget(v)
    v.set_progress(1, 3)
    assert v.bar.value() == 33


def test_panel_group_cards(tmp_path, make_image, qtbot):
    photos = folder(tmp_path, make_image)
    v = PanelView(tmp_path, photos, FolderState.open(tmp_path))
    qtbot.addWidget(v)
    assert v.cards[Group.SEM_PESSOA].isHidden()
    v.refresh_groups({Group.SEM_PESSOA: photos[:2], Group.PRINT: []})
    assert not v.cards[Group.SEM_PESSOA].isHidden()
    assert "2 fotos" in v.cards[Group.SEM_PESSOA].text()
    assert v.cards[Group.PRINT].isHidden()


def test_panel_group_click_emits(tmp_path, make_image, qtbot):
    photos = folder(tmp_path, make_image)
    v = PanelView(tmp_path, photos, FolderState.open(tmp_path))
    qtbot.addWidget(v)
    v.refresh_groups({Group.DUVIDOSA: photos})
    with qtbot.waitSignal(v.review_group) as sig:
        v.cards[Group.DUVIDOSA].click()
    assert sig.args == [Group.DUVIDOSA]


def test_panel_read_only_hides_actions(tmp_path, make_image, qtbot):
    photos = folder(tmp_path, make_image)
    v = PanelView(tmp_path, photos, FolderState.open(tmp_path), read_only=True)
    qtbot.addWidget(v)
    assert v.btn_repetidas.isHidden()
    assert "somente leitura" in v.notice.text().lower()


def test_start_asks_about_subfolders(tmp_path, make_image, qtbot, monkeypatch):
    make_image(tmp_path / "a.jpg")
    make_image(tmp_path / "Viagem" / "b.jpg")
    make_image(tmp_path / "Viagem" / "c.jpg")
    asked = []
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a, **k: str(tmp_path))
    monkeypatch.setattr(QMessageBox, "question", lambda parent, title, text, *a, **k: (asked.append(text), QMessageBox.Yes)[1])
    v = StartView()
    qtbot.addWidget(v)
    with qtbot.waitSignal(v.folder_chosen) as sig:
        v.choose_folder()
    assert sig.args == [Path(tmp_path), True]
    assert "achei mais 2 fotos em 1 subpasta" in asked[0]


def test_start_empty_folder_warns(tmp_path, qtbot, monkeypatch):
    (tmp_path / "video.mp4").write_bytes(b"x")
    warned = []
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a, **k: str(tmp_path))
    monkeypatch.setattr(QMessageBox, "information", lambda parent, title, text, *a, **k: warned.append(text))
    v = StartView()
    qtbot.addWidget(v)
    emitted = []
    v.folder_chosen.connect(lambda *a: emitted.append(a))
    v.choose_folder()
    assert warned == ["Nenhuma foto encontrada nesta pasta."] and emitted == []
