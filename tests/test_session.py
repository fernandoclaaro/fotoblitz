from fotoblitz.core.models import Decision, Photo
from fotoblitz.core.state import FolderState
from fotoblitz.review.session import ReviewSession


def photos(tmp_path, n, prefix="f"):
    out = []
    for i in range(n):
        p = tmp_path / f"{prefix}{i}.jpg"
        p.write_bytes(b"x" * (i + 1))
        st = p.stat()
        out.append(Photo(rel=p.name, path=p, size=st.st_size, mtime=st.st_mtime + i))
    return out


def test_premark_unseen_never_deletable(tmp_path):
    ph = photos(tmp_path, 5)
    s = ReviewSession(ph, FolderState.open(tmp_path), premark=True, universe=ph)
    s.mark_shown(s.current.rel)
    s.next()
    s.mark_shown(s.current.rel)
    s.next()
    assert [p.rel for p in s.deletable()] == ["f0.jpg", "f1.jpg"]
    s.mark_shown(s.current.rel)
    s.finalize_current()
    assert len(s.deletable()) == 3


def test_keep_overrides_premark(tmp_path):
    ph = photos(tmp_path, 3)
    s = ReviewSession(ph, FolderState.open(tmp_path), premark=True, universe=ph)
    assert s.decision_of("f0.jpg") == Decision.APAGAR
    s.decide(Decision.MANTER)
    s.next()
    assert ph[0] not in s.deletable()
    assert s.decision_of("f0.jpg") == Decision.MANTER
    assert s.index == 2


def test_no_premark_in_all_mode(tmp_path):
    ph = photos(tmp_path, 4)
    s = ReviewSession(ph, FolderState.open(tmp_path), premark=False, universe=ph)
    s.next()
    s.next()
    s.finalize_current()
    assert s.deletable() == []
    assert s.decision_of("f0.jpg") is None


def test_resume_index(tmp_path):
    ph = photos(tmp_path, 5)
    st = FolderState.open(tmp_path)
    for p in ph[:3]:
        st.set_decision(p.rel, Decision.MANTER)
    s = ReviewSession(ph, FolderState.open(tmp_path), premark=True, universe=ph)
    assert s.index == 3 and s.current == ph[3]


def test_apply_deleted(tmp_path):
    ph = photos(tmp_path, 4)
    st = FolderState.open(tmp_path)
    s = ReviewSession(ph, st, premark=False, universe=ph)
    s.decide(Decision.APAGAR)
    s.apply_deleted(["f0.jpg"])
    assert s.total == 3
    assert FolderState.open(tmp_path).decisions["f0.jpg"] == Decision.APAGADA
    assert s.deletable() == []


def test_f_is_global(tmp_path):
    ph = photos(tmp_path, 4)
    st = FolderState.open(tmp_path)
    s1 = ReviewSession(ph[:2], st, premark=True, universe=ph)  # grupo sem_pessoa
    s1.mark_shown(s1.current.rel)
    s1.finalize_current()
    s2 = ReviewSession(ph[2:], st, premark=True, universe=ph)  # grupo borrada
    s2.mark_shown(s2.current.rel)
    s2.finalize_current()
    assert {p.rel for p in s2.deletable()} == {"f0.jpg", "f2.jpg"}


def test_counts(tmp_path):
    ph = photos(tmp_path, 4)
    s = ReviewSession(ph, FolderState.open(tmp_path), premark=True, universe=ph)
    s.decide(Decision.MANTER)
    s.mark_shown(s.current.rel)
    s.next()
    assert s.counts() == {"manter": 1, "apagar": 3, "vistas": 2}


def test_empty_session(tmp_path):
    s = ReviewSession([], FolderState.open(tmp_path), premark=True, universe=[])
    assert s.current is None and s.total == 0
    s.next(); s.prev(); s.finalize_current()
    assert s.deletable() == []


def test_not_shown_is_never_confirmed(tmp_path):
    """Passar por uma foto que não chegou a aparecer (ainda carregando) não a confirma."""
    ph = photos(tmp_path, 3)
    s = ReviewSession(ph, FolderState.open(tmp_path), premark=True, universe=ph)
    s.next()
    s.next()
    s.finalize_current()
    assert s.deletable() == []
