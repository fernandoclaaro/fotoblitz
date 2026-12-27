import os
import sys

from fotoblitz.core.models import Decision, Photo
from fotoblitz.core.scan import scan_folder
from fotoblitz.core.state import FolderState


def photo(tmp_path, name, data=b"x"):
    p = tmp_path / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    st = p.stat()
    return Photo(rel=p.relative_to(tmp_path).as_posix(), path=p, size=st.st_size, mtime=st.st_mtime)


def test_decisions_persist(tmp_path):
    s = FolderState.open(tmp_path)
    s.set_decision("a.jpg", Decision.APAGAR)
    s.set_decision("a.jpg", Decision.MANTER)
    s.set_decision("b.jpg", Decision.APAGAR)
    s2 = FolderState.open(tmp_path)
    assert s2.decisions == {"a.jpg": Decision.MANTER, "b.jpg": Decision.APAGAR}


def test_analysis_invalidated_on_change(tmp_path):
    ph = photo(tmp_path, "a.jpg")
    s = FolderState.open(tmp_path)
    s.analysis_put(ph, {"pessoa": "sem_pessoa"})
    assert FolderState.open(tmp_path).analysis_get(ph) == {"pessoa": "sem_pessoa"}
    os.utime(ph.path, (ph.mtime + 100, ph.mtime + 100))
    changed = scan_folder(tmp_path, False)[0]
    assert FolderState.open(tmp_path).analysis_get(changed) is None


def test_missing_files_ignored(tmp_path):
    s = FolderState.open(tmp_path)
    s.set_decision("sumiu.jpg", Decision.APAGAR)
    s.set_decision("fica.jpg", Decision.MANTER)
    s2 = FolderState.open(tmp_path)
    s2.prune({"fica.jpg"})
    assert s2.decisions == {"fica.jpg": Decision.MANTER}


def test_rel_keys_with_accents(tmp_path):
    ph = photo(tmp_path, "Família 😊/IMG_1.jpg")
    s = FolderState.open(tmp_path)
    s.set_decision(ph.rel, Decision.APAGAR)
    s.analysis_put(ph, {"nitidez": 1.5})
    s2 = FolderState.open(tmp_path)
    assert s2.decisions[ph.rel] == Decision.APAGAR
    assert s2.analysis_get(ph) == {"nitidez": 1.5}


def test_marked_lists_only_apagar(tmp_path):
    a, b, c = (photo(tmp_path, n) for n in ("a.jpg", "b.jpg", "c.jpg"))
    s = FolderState.open(tmp_path)
    s.set_decision("a.jpg", Decision.APAGAR)
    s.set_decision("b.jpg", Decision.MANTER)
    assert s.marked([a, b, c]) == [a]


def test_hidden_dir_created(tmp_path):
    FolderState.open(tmp_path)
    d = tmp_path / ".fotoblitz"
    assert d.is_dir()
    if sys.platform == "win32":
        import ctypes
        assert ctypes.windll.kernel32.GetFileAttributesW(str(d)) & 2


def test_custom_state_dir(tmp_path):
    root, other = tmp_path / "fotos", tmp_path / "fora"
    root.mkdir()
    s = FolderState.open(root, state_dir=other)
    s.set_decision("a.jpg", Decision.MANTER)
    assert not (root / ".fotoblitz").exists()
    assert FolderState.open(root, state_dir=other).decisions == {"a.jpg": Decision.MANTER}


def test_decision_not_inherited_by_new_file_same_name(tmp_path):
    ph = photo(tmp_path, "IMG_0001.jpg", b"foto antiga")
    s = FolderState.open(tmp_path)
    s.set_decision(ph.rel, Decision.APAGAR)
    ph.path.unlink()
    (tmp_path / "IMG_0001.jpg").write_bytes(b"outra foto, outro tamanho")
    from fotoblitz.core.scan import scan_folder
    s2 = FolderState.open(tmp_path)
    s2.reconcile(scan_folder(tmp_path, False))
    assert s2.decisions == {}


def test_deleted_marker_dropped_when_file_returns(tmp_path):
    ph = photo(tmp_path, "a.jpg")
    s = FolderState.open(tmp_path)
    s.set_decision(ph.rel, Decision.APAGADA)  # foi para a Lixeira... e a pessoa restaurou
    from fotoblitz.core.scan import scan_folder
    s2 = FolderState.open(tmp_path)
    s2.reconcile(scan_folder(tmp_path, False))
    assert "a.jpg" not in s2.decisions


def test_unchanged_file_keeps_decision(tmp_path):
    ph = photo(tmp_path, "a.jpg")
    s = FolderState.open(tmp_path)
    s.set_decision(ph.rel, Decision.APAGAR)
    from fotoblitz.core.scan import scan_folder
    s2 = FolderState.open(tmp_path)
    s2.reconcile(scan_folder(tmp_path, False))
    assert s2.decisions == {"a.jpg": Decision.APAGAR}
