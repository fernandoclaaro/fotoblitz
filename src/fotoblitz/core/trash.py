"""Apagar = mandar para a Lixeira do Windows. Onde não existe Lixeira
(pendrive, cartão SD, FAT/exFAT, rede), move para "FotoBlitz - Apagadas"."""
import os
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

import send2trash

from fotoblitz.core.models import Photo

APAGADAS_DIR = "FotoBlitz - Apagadas"
DRIVE_REMOVABLE, DRIVE_REMOTE = 2, 4


@dataclass
class DeleteReport:
    trashed: list[str] = field(default_factory=list)
    moved: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)
    bytes: int = 0
    moved_to: Path | None = None


def has_recycle_bin(path: Path | str) -> bool:
    s = str(path)
    if s.startswith("\\\\") or s.startswith("//"):
        return False
    if sys.platform != "win32":
        return True
    import ctypes

    root = os.path.splitdrive(os.path.abspath(s))[0] + "\\"
    k32 = ctypes.windll.kernel32
    if k32.GetDriveTypeW(root) in (DRIVE_REMOVABLE, DRIVE_REMOTE):
        return False
    fs = ctypes.create_unicode_buffer(32)
    if k32.GetVolumeInformationW(root, None, 0, None, None, None, fs, 32):
        if fs.value.upper() in ("FAT", "FAT32", "EXFAT"):
            return False
    return True


def _bin_settings(path) -> tuple[bool, int | None]:
    """(apaga_na_hora, capacidade_em_bytes) da Lixeira do disco, lidos do registro do Windows."""
    if sys.platform != "win32":
        return False, None
    import ctypes
    import winreg

    root = os.path.splitdrive(os.path.abspath(str(path)))[0] + "\\"
    buf = ctypes.create_unicode_buffer(64)
    if not ctypes.windll.kernel32.GetVolumeNameForVolumeMountPointW(root, buf, 64):
        return False, None
    guid = buf.value[buf.value.find("{"):buf.value.find("}") + 1]
    key = rf"Software\Microsoft\Windows\CurrentVersion\Explorer\BitBucket\Volume\{guid}"
    nuke, cap = False, None
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as k:
            try:
                nuke = bool(winreg.QueryValueEx(k, "NukeOnDelete")[0])
            except OSError:
                pass
            try:
                cap = int(winreg.QueryValueEx(k, "MaxCapacity")[0]) * 1024 * 1024
            except OSError:
                pass
    except OSError:
        pass
    return nuke, cap


def recycle_bin_fits(path, nbytes: int) -> bool:
    """False se a Lixeira deste disco apaga na hora ou é menor que o lote (o Windows apagaria de vez)."""
    try:
        nuke, cap = _bin_settings(path)
    except Exception:
        return True
    if nuke:
        return False
    if cap is None:
        try:
            cap = int(shutil.disk_usage(str(path)).total * 0.05)  # padrão do Windows: ~5% do disco
        except OSError:
            return True
    return nbytes <= cap


def unique_path(dest: Path) -> Path:
    if not dest.exists():
        return dest
    n = 2
    while True:
        cand = dest.with_name(f"{dest.stem} ({n}){dest.suffix}")
        if not cand.exists():
            return cand
        n += 1


def remove_photos(root: Path, photos: list[Photo], use_trash: bool | None = None) -> DeleteReport:
    root = Path(root)
    if use_trash is None:
        use_trash = has_recycle_bin(root)
    rep = DeleteReport()
    for ph in photos:
        try:
            size = ph.path.stat().st_size
            if use_trash:
                send2trash.send2trash(str(ph.path))
                rep.trashed.append(ph.rel)
            else:
                dest = unique_path(root / APAGADAS_DIR / ph.rel)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(ph.path), str(dest))
                rep.moved.append(ph.rel)
                rep.moved_to = root / APAGADAS_DIR
            rep.bytes += size
        except Exception:
            rep.failed.append(ph.rel)
    return rep
