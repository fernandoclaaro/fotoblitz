import os
import stat

import pytest
import send2trash

from fotoblitz.core import trash
from fotoblitz.core.models import Photo
from fotoblitz.core.trash import DeleteReport, has_recycle_bin, remove_photos, unique_path


def mk(root, rel, data=b"abc"):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    st = p.stat()
    return Photo(rel=rel, path=p, size=st.st_size, mtime=st.st_mtime)


def test_uses_trash_when_available(tmp_path, monkeypatch):
    sent = []
    monkeypatch.setattr(send2trash, "send2trash", lambda p: (sent.append(str(p)), os.remove(p)))
    ph = mk(tmp_path, "a.jpg")
    r = remove_photos(tmp_path, [ph], use_trash=True)
    assert r.trashed == ["a.jpg"] and r.moved == [] and sent == [str(ph.path)]
    assert r.moved_to is None


def test_moves_when_no_trash(tmp_path):
    ph = mk(tmp_path, "sub/a.jpg")
    r = remove_photos(tmp_path, [ph], use_trash=False)
    dest = tmp_path / "FotoBlitz - Apagadas" / "sub" / "a.jpg"
    assert dest.read_bytes() == b"abc" and not ph.path.exists()
    assert r.moved == ["sub/a.jpg"] and r.moved_to == tmp_path / "FotoBlitz - Apagadas"


def test_collision_suffix(tmp_path):
    old = tmp_path / "FotoBlitz - Apagadas" / "a.jpg"
    old.parent.mkdir()
    old.write_bytes(b"velha")
    ph = mk(tmp_path, "a.jpg")
    remove_photos(tmp_path, [ph], use_trash=False)
    assert old.read_bytes() == b"velha"
    assert (old.parent / "a (2).jpg").read_bytes() == b"abc"
    assert unique_path(old) == old.parent / "a (3).jpg"


def test_failed_reported(tmp_path, monkeypatch):
    a, b = mk(tmp_path, "a.jpg"), mk(tmp_path, "b.jpg")

    def fake(p):
        if str(p).endswith("a.jpg"):
            raise OSError("arquivo em uso")
        os.remove(p)

    monkeypatch.setattr(send2trash, "send2trash", fake)
    r = remove_photos(tmp_path, [a, b], use_trash=True)
    assert r.failed == ["a.jpg"] and r.trashed == ["b.jpg"] and a.path.exists()


def test_bytes_sum(tmp_path):
    ph = [mk(tmp_path, "a.jpg", b"1" * 10), mk(tmp_path, "b.jpg", b"2" * 25)]
    assert remove_photos(tmp_path, ph, use_trash=False).bytes == 35


def test_missing_file_is_failed(tmp_path):
    ph = mk(tmp_path, "a.jpg")
    ph.path.unlink()
    r = remove_photos(tmp_path, [ph], use_trash=False)
    assert r.failed == ["a.jpg"]


def test_has_recycle_bin_network_and_local(tmp_path):
    assert has_recycle_bin(r"\\servidor\fotos") is False
    if os.name == "nt":
        assert has_recycle_bin(tmp_path) is True


def test_recycle_bin_fits(tmp_path, monkeypatch):
    from fotoblitz.core.trash import recycle_bin_fits
    monkeypatch.setattr(trash, "_bin_settings", lambda root: (True, 10**12))
    assert recycle_bin_fits(tmp_path, 10) is False          # "apagar na hora" ligado
    monkeypatch.setattr(trash, "_bin_settings", lambda root: (False, 100))
    assert recycle_bin_fits(tmp_path, 200) is False         # lote maior que a Lixeira
    monkeypatch.setattr(trash, "_bin_settings", lambda root: (False, 10**9))
    assert recycle_bin_fits(tmp_path, 200) is True
