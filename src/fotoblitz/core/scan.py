"""Lista as fotos de uma pasta. Só usa stat: nunca abre arquivos (rápido em pastas enormes)."""
import os
from pathlib import Path

from fotoblitz.core.models import IGNORED_DIRS, PHOTO_EXTS, Photo


def _is_photo(name: str) -> bool:
    return os.path.splitext(name)[1].lower() in PHOTO_EXTS


def _walk(root: Path, current: Path, recursive: bool, out: list[Photo]) -> None:
    try:
        entries = list(os.scandir(current))
    except OSError:
        return
    for e in entries:
        try:
            if e.is_dir(follow_symlinks=False):
                if recursive and e.name not in IGNORED_DIRS:
                    _walk(root, Path(e.path), True, out)
            elif e.is_file(follow_symlinks=False) and _is_photo(e.name):
                st = e.stat()
                rel = Path(e.path).relative_to(root).as_posix()
                out.append(Photo(rel=rel, path=Path(e.path), size=st.st_size, mtime=st.st_mtime))
        except OSError:
            continue


def scan_folder(root: Path, include_subfolders: bool) -> list[Photo]:
    root = Path(root)
    out: list[Photo] = []
    _walk(root, root, include_subfolders, out)
    out.sort(key=lambda p: (p.mtime, p.rel))
    return out


def count_subfolder_photos(root: Path) -> tuple[int, int]:
    """(fotos dentro de subpastas, quantidade de subpastas que têm fotos)."""
    root = Path(root)
    photos = [p for p in scan_folder(root, True) if "/" in p.rel]
    dirs = {p.rel.rsplit("/", 1)[0] for p in photos}
    return len(photos), len(dirs)
