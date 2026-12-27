"""Repetidas: cópias idênticas byte a byte. NUNCA apaga: só move as cópias
extras para a subpasta "Repetidas" e anota de qual foto cada uma é cópia."""
import csv
import hashlib
import re
import shutil
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from fotoblitz.core.models import Photo
from fotoblitz.core.trash import unique_path

REPETIDAS_DIR = "Repetidas"
_SUFFIX = re.compile(r"\(\d+\)$")


@dataclass
class DuplicateGroup:
    keep: Photo
    extras: list[Photo]


def _sha1(path: Path) -> str:
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _keep_key(p: Photo):
    stem = Path(p.rel).stem.strip()
    return (bool(_SUFFIX.search(stem)), len(p.rel), p.mtime, p.rel)


def find_duplicates(photos: list[Photo], progress: Callable[[int, int], None] | None = None) -> list[DuplicateGroup]:
    by_size: dict[int, list[Photo]] = defaultdict(list)
    for p in photos:
        by_size[p.size].append(p)
    candidates = [p for g in by_size.values() if len(g) > 1 for p in g]
    by_hash: dict[tuple[int, str], list[Photo]] = defaultdict(list)
    total = len(candidates)
    for i, p in enumerate(candidates, 1):
        try:
            by_hash[(p.size, _sha1(p.path))].append(p)
        except OSError:
            pass
        if progress:
            progress(i, total)
    if progress and total == 0:
        progress(0, 0)
    groups = []
    for g in by_hash.values():
        if len(g) > 1:
            g = sorted(g, key=_keep_key)
            groups.append(DuplicateGroup(keep=g[0], extras=g[1:]))
    groups.sort(key=lambda d: d.keep.rel)
    return groups


def move_duplicates(root: Path, groups: list[DuplicateGroup]) -> int:
    root = Path(root)
    dest_root = root / REPETIDAS_DIR
    reg = dest_root / "_registro.csv"
    moved = 0
    rows = []
    for g in groups:
        for p in g.extras:
            try:
                dest = unique_path(dest_root / p.rel)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(p.path), str(dest))
            except OSError:
                continue
            rows.append([p.rel, g.keep.rel])
            moved += 1
    if rows:
        new = not reg.exists()
        with open(reg, "a", encoding="utf-8", newline="") as f:
            w = csv.writer(f, delimiter=";")
            if new:
                w.writerow(["arquivo", "igual_a"])
            w.writerows(rows)
    return moved
