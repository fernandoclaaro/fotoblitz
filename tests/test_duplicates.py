import csv

from fotoblitz.analysis.duplicates import find_duplicates, move_duplicates
from fotoblitz.core.scan import scan_folder


def write(root, rel, data):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)


def all_files(root):
    return sorted(p for p in root.rglob("*") if p.is_file() and p.suffix == ".jpg")


def test_identical_grouped(tmp_path):
    write(tmp_path, "a (2).jpg", b"AAAA")
    write(tmp_path, "a.jpg", b"AAAA")
    write(tmp_path, "b.jpg", b"BBBB")
    groups = find_duplicates(scan_folder(tmp_path, False))
    assert len(groups) == 1
    assert groups[0].keep.rel == "a.jpg"
    assert [p.rel for p in groups[0].extras] == ["a (2).jpg"]


def test_progress_called(tmp_path):
    write(tmp_path, "a.jpg", b"AAAA")
    write(tmp_path, "c.jpg", b"AAAA")
    calls = []
    find_duplicates(scan_folder(tmp_path, False), progress=lambda d, t: calls.append((d, t)))
    assert calls and calls[-1][0] == calls[-1][1]


def test_move_never_deletes(tmp_path):
    for n in ("x.jpg", "x (1).jpg", "x (2).jpg", "y.jpg"):
        write(tmp_path, n, b"same" if n.startswith("x") else b"other!")
    before = len(all_files(tmp_path))
    moved = move_duplicates(tmp_path, find_duplicates(scan_folder(tmp_path, False)))
    assert moved == 2
    assert len(all_files(tmp_path)) == before
    assert (tmp_path / "x.jpg").exists()
    assert sorted(p.name for p in (tmp_path / "Repetidas").glob("*.jpg")) == ["x (1).jpg", "x (2).jpg"]


def test_registry_written(tmp_path):
    write(tmp_path, "sub/a.jpg", b"AAAA")
    write(tmp_path, "a.jpg", b"AAAA")
    move_duplicates(tmp_path, find_duplicates(scan_folder(tmp_path, True)))
    with open(tmp_path / "Repetidas" / "_registro.csv", encoding="utf-8") as f:
        rows = list(csv.reader(f, delimiter=";"))
    assert rows[0] == ["arquivo", "igual_a"]
    assert rows[1] == ["sub/a.jpg", "a.jpg"]
    assert (tmp_path / "Repetidas" / "sub" / "a.jpg").exists()


def test_collision_in_repetidas(tmp_path):
    write(tmp_path, "Repetidas/a (2).jpg", b"antiga")
    write(tmp_path, "a.jpg", b"AAAA")
    write(tmp_path, "a (2).jpg", b"AAAA")
    move_duplicates(tmp_path, find_duplicates(scan_folder(tmp_path, False)))
    assert (tmp_path / "Repetidas" / "a (2).jpg").read_bytes() == b"antiga"
    assert (tmp_path / "Repetidas" / "a (2) (2).jpg").read_bytes() == b"AAAA"
