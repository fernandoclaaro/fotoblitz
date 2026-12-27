import builtins
import time
from pathlib import Path

import pytest

from fotoblitz.core.scan import count_subfolder_photos, scan_folder


def touch(p: Path, data: bytes = b"x") -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)


def test_only_photos(tmp_path):
    for n in ["a.jpg", "b.HEIC", "c.mp4", "d.mov", "e.txt", "f.png"]:
        touch(tmp_path / n)
    assert {p.rel for p in scan_folder(tmp_path, False)} == {"a.jpg", "b.HEIC", "f.png"}


def test_subfolders_flag(tmp_path):
    touch(tmp_path / "x.jpg")
    touch(tmp_path / "sub" / "y.jpg")
    assert len(scan_folder(tmp_path, False)) == 1
    assert len(scan_folder(tmp_path, True)) == 2
    assert count_subfolder_photos(tmp_path) == (1, 1)


def test_ignored_dirs(tmp_path):
    touch(tmp_path / "ok.jpg")
    for d in [".fotoblitz", "Repetidas", "FotoBlitz - Apagadas"]:
        touch(tmp_path / d / "z.jpg")
    assert [p.rel for p in scan_folder(tmp_path, True)] == ["ok.jpg"]


def test_same_name_different_folders(tmp_path):
    touch(tmp_path / "Família 😊" / "IMG_1.jpg")
    touch(tmp_path / "Viagem" / "IMG_1.jpg")
    rels = {p.rel for p in scan_folder(tmp_path, True)}
    assert rels == {"Família 😊/IMG_1.jpg", "Viagem/IMG_1.jpg"}


def test_large_folder_fast(tmp_path, monkeypatch):
    for i in range(5000):
        (tmp_path / f"f{i}.jpg").write_bytes(b"x")

    def no_open(*a, **k):
        raise AssertionError("scan_folder não pode abrir arquivos")

    monkeypatch.setattr(builtins, "open", no_open)
    t = time.perf_counter()
    photos = scan_folder(tmp_path, True)
    assert time.perf_counter() - t < 5.0  # folga para PC ocupado ou CI lento; o que importa é não abrir arquivos
    assert len(photos) == 5000
