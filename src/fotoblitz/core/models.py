from dataclasses import dataclass
from enum import Enum
from pathlib import Path

PHOTO_EXTS: frozenset[str] = frozenset({".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".gif", ".bmp", ".tif", ".tiff"})
IGNORED_DIRS: frozenset[str] = frozenset({".fotoblitz", "Repetidas", "FotoBlitz - Apagadas"})


@dataclass(frozen=True)
class Photo:
    rel: str  # caminho relativo à pasta escolhida, sempre com "/"
    path: Path
    size: int
    mtime: float


class Decision(str, Enum):
    MANTER = "manter"
    APAGAR = "apagar"
    APAGADA = "apagada"


class Group(str, Enum):
    TODAS = "todas"
    REPETIDAS = "repetidas"
    PARECIDAS = "parecidas"
    SEM_PESSOA = "sem_pessoa"
    DUVIDOSA = "duvidosa"
    BORRADA = "borrada"
    PRINT = "print"


PREMARKED: frozenset[Group] = frozenset({Group.SEM_PESSOA, Group.DUVIDOSA, Group.BORRADA, Group.PRINT})
