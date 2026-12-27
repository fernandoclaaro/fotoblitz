import numpy as np
from PIL import Image

from fotoblitz.analysis import runner as runner_mod
from fotoblitz.analysis.runner import AnalysisRunner, analyze_photo, groups_from_state
from fotoblitz.core.models import Decision, Group
from fotoblitz.core.scan import scan_folder
from fotoblitz.core.state import FolderState


def noisy(path, seed):
    a = np.random.default_rng(seed).integers(0, 255, (300, 400, 3), dtype=np.uint8)
    Image.fromarray(a).save(path)


def test_corrupt_photo_is_erro(tmp_path):
    (tmp_path / "bad.jpg").write_text("não é foto")
    data = analyze_photo(scan_folder(tmp_path, False)[0], None)
    assert data["pessoa"] == "erro" and data["phash"] is None


def test_analyze_without_detector_omits_pessoa(tmp_path):
    noisy(tmp_path / "a.jpg", 1)
    data = analyze_photo(scan_folder(tmp_path, False)[0], None)
    assert "pessoa" not in data
    assert data["nitidez"] > 0 and len(data["phash"]) == 16 and data["print"] is False


def test_runner_fills_state_and_resumes(tmp_path, qtbot, monkeypatch):
    for i in range(5):
        noisy(tmp_path / f"f{i}.jpg", i)
    photos = scan_folder(tmp_path, False)
    calls = []
    real = runner_mod.analyze_photo
    monkeypatch.setattr(runner_mod, "analyze_photo", lambda p, d: (calls.append(p.rel), real(p, d))[1])

    state = FolderState.open(tmp_path)
    r = AnalysisRunner()
    progress = []
    r.progress.connect(lambda d, t: progress.append((d, t)))
    with qtbot.waitSignal(r.finished, timeout=20000):
        r.start(tmp_path, photos, state)
    assert len(calls) == 5 and progress[-1] == (5, 5)
    assert all(FolderState.open(tmp_path).analysis_get(p) is not None for p in photos)

    r2 = AnalysisRunner()
    with qtbot.waitSignal(r2.finished, timeout=20000):
        r2.start(tmp_path, photos, FolderState.open(tmp_path))
    assert len(calls) == 5


def test_runner_stop(tmp_path, qtbot):
    for i in range(30):
        noisy(tmp_path / f"f{i}.jpg", i)
    r = AnalysisRunner()
    r.progress.connect(lambda d, t: r.stop())
    with qtbot.waitSignal(r.finished, timeout=20000):
        r.start(tmp_path, scan_folder(tmp_path, False), FolderState.open(tmp_path))
    done = sum(FolderState.open(tmp_path).analysis_get(p) is not None for p in scan_folder(tmp_path, False))
    assert 1 <= done < 30


def test_groups_from_state(tmp_path):
    for n in ("a", "b", "c", "d", "e", "f"):
        (tmp_path / f"{n}.jpg").write_bytes(n.encode())
    ph = {p.rel: p for p in scan_folder(tmp_path, False)}
    st = FolderState.open(tmp_path)
    base = {"nitidez": 500.0, "brilho": 120.0, "print": False, "phash": None, "ts": 0.0}
    st.analysis_put(ph["a.jpg"], {**base, "pessoa": "sem_pessoa"})
    st.analysis_put(ph["b.jpg"], {**base, "pessoa": "duvidosa"})
    st.analysis_put(ph["c.jpg"], {**base, "pessoa": "pessoa", "nitidez": 5.0})
    st.analysis_put(ph["d.jpg"], {**base, "pessoa": "pessoa", "print": True})
    st.analysis_put(ph["e.jpg"], {**base, "pessoa": "pessoa", "phash": "ffffffffffffffff", "ts": 100.0})
    st.analysis_put(ph["f.jpg"], {**base, "pessoa": "pessoa", "phash": "fffffffffffffffe", "ts": 102.0})
    g = groups_from_state(list(ph.values()), st)
    rels = {k: [p.rel for p in v] for k, v in g.items()}
    assert rels[Group.SEM_PESSOA] == ["a.jpg"]
    assert rels[Group.DUVIDOSA] == ["b.jpg"]
    assert rels[Group.BORRADA] == ["c.jpg"]
    assert rels[Group.PRINT] == ["d.jpg"]
    assert rels[Group.PARECIDAS] == ["e.jpg", "f.jpg"]
    assert Group.REPETIDAS not in g


def test_groups_skip_deleted(tmp_path):
    (tmp_path / "a.jpg").write_bytes(b"a")
    p = scan_folder(tmp_path, False)[0]
    st = FolderState.open(tmp_path)
    st.analysis_put(p, {"pessoa": "sem_pessoa", "nitidez": 500.0, "brilho": 100.0, "print": False, "phash": None, "ts": 0})
    st.set_decision(p.rel, Decision.APAGADA)
    assert groups_from_state([p], st)[Group.SEM_PESSOA] == []


def test_unexpected_error_is_recorded(tmp_path, qtbot, monkeypatch):
    noisy(tmp_path / "a.jpg", 1)
    def boom(p, d):
        raise MemoryError("imagem gigante")
    monkeypatch.setattr(runner_mod, "analyze_photo", boom)
    photos = scan_folder(tmp_path, False)
    r = AnalysisRunner()
    with qtbot.waitSignal(r.finished, timeout=20000):
        r.start(tmp_path, photos, FolderState.open(tmp_path))
    assert FolderState.open(tmp_path).analysis_get(photos[0])["pessoa"] == "erro"
