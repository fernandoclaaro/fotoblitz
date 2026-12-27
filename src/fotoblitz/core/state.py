"""Estado de uma pasta: decisões (manter/apagar) e cache da análise, em `.fotoblitz/`.

Arquivos JSON lines (uma linha por gravação, a última vence), assim fechar o
programa no meio nunca perde o que já foi decidido.
"""
import json
import sys
from pathlib import Path

from fotoblitz.core.models import Decision, Photo

STATE_DIR = ".fotoblitz"
DECISIONS_FILE = "decisoes.jsonl"
ANALYSIS_FILE = "analise.jsonl"


def _hide(path: Path) -> None:
    if sys.platform == "win32":
        import ctypes

        attrs = ctypes.windll.kernel32.GetFileAttributesW(str(path))
        if attrs != -1 and not attrs & 2:
            ctypes.windll.kernel32.SetFileAttributesW(str(path), attrs | 2)


def _read_jsonl(path: Path):
    if not path.exists():
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue  # linha cortada (queda de energia): ignora


class FolderState:
    def __init__(self, root: Path, state_dir: Path | None = None):
        self.root = Path(root)
        self.dir = Path(state_dir) if state_dir else self.root / STATE_DIR
        self.decisions: dict[str, Decision] = {}
        self._stamp: dict[str, tuple[int, float] | None] = {}  # (tamanho, data) do arquivo quando decidiu
        self._analysis: dict[str, dict] = {}

    @classmethod
    def open(cls, root: Path, state_dir: Path | None = None) -> "FolderState":
        """state_dir: onde guardar (padrão `<pasta>/.fotoblitz`; pasta somente leitura usa outro lugar)."""
        s = cls(root, state_dir)
        s.dir.mkdir(parents=True, exist_ok=True)
        if state_dir is None:
            _hide(s.dir)
        for row in _read_jsonl(s.dir / DECISIONS_FILE):
            try:
                s.decisions[row["rel"]] = Decision(row["d"])
            except (KeyError, ValueError):
                continue
            s._stamp[row["rel"]] = (row["size"], row["mtime"]) if "size" in row else None
        for row in _read_jsonl(s.dir / ANALYSIS_FILE):
            if "rel" in row:
                s._analysis[row["rel"]] = row
        return s

    def _append(self, name: str, row: dict) -> None:
        with open(self.dir / name, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()

    def set_decision(self, rel: str, d: Decision) -> None:
        row = {"rel": rel, "d": d.value}
        stamp = None
        if d != Decision.APAGADA:
            try:
                st = (self.root / rel).stat()
                stamp = (st.st_size, st.st_mtime)
                row["size"], row["mtime"] = stamp
            except OSError:
                pass
        self.decisions[rel] = d
        self._stamp[rel] = stamp
        self._append(DECISIONS_FILE, row)

    def analysis_get(self, photo: Photo) -> dict | None:
        row = self._analysis.get(photo.rel)
        if not row or row.get("size") != photo.size or row.get("mtime") != photo.mtime:
            return None
        return row["data"]

    def analysis_put(self, photo: Photo, data: dict) -> None:
        row = {"rel": photo.rel, "size": photo.size, "mtime": photo.mtime, "data": data}
        self._analysis[photo.rel] = row
        self._append(ANALYSIS_FILE, row)

    def marked(self, photos: list[Photo]) -> list[Photo]:
        return [p for p in photos if self.decisions.get(p.rel) == Decision.APAGAR]

    def reconcile(self, photos: list[Photo]) -> None:
        """Esquece decisões que não valem mais para o arquivo que está lá agora:
        arquivo sumiu; outro arquivo com o mesmo nome (tamanho/data diferentes);
        ou foto marcada como apagada que voltou (restaurada da Lixeira)."""
        by_rel = {p.rel: p for p in photos}
        keep = {}
        for rel, d in self.decisions.items():
            p = by_rel.get(rel)
            if p is None:
                continue
            if d == Decision.APAGADA:
                continue
            stamp = self._stamp.get(rel)
            if stamp is not None and (stamp[0] != p.size or stamp[1] != p.mtime):
                continue
            keep[rel] = d
        self.decisions = keep
        self._analysis = {k: v for k, v in self._analysis.items() if k in by_rel}

    def prune(self, existing: set[str]) -> None:
        self.decisions = {k: v for k, v in self.decisions.items() if k in existing}
        self._analysis = {k: v for k, v in self._analysis.items() if k in existing}
