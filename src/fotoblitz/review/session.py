"""Lógica da revisão foto a foto, sem Qt (testável).

Regra de ouro: só vai para a Lixeira o que a pessoa VIU. Uma foto pré-marcada
para apagar só vira APAGAR gravado quando sai da tela (ou com F estando nela).
"""
from fotoblitz.core.models import Decision, Photo
from fotoblitz.core.state import FolderState


class ReviewSession:
    def __init__(self, photos: list[Photo], state: FolderState, premark: bool, universe: list[Photo]):
        self.state = state
        self.premark = premark
        self.universe = [p for p in universe if state.decisions.get(p.rel) != Decision.APAGADA]
        self.photos = [p for p in photos if state.decisions.get(p.rel) != Decision.APAGADA]
        self.shown: set[str] = set()  # fotos que de fato apareceram na tela (a tela avisa)
        self.index = next(
            (i for i, p in enumerate(self.photos) if p.rel not in state.decisions),
            max(len(self.photos) - 1, 0),
        )

    @property
    def current(self) -> Photo | None:
        return self.photos[self.index] if self.photos else None

    @property
    def total(self) -> int:
        return len(self.photos)

    def decision_of(self, rel: str) -> Decision | None:
        d = self.state.decisions.get(rel)
        if d is None and self.premark:
            return Decision.APAGAR
        return d

    def mark_shown(self, rel: str) -> None:
        self.shown.add(rel)

    def _confirm_current(self) -> None:
        cur = self.current
        if cur is not None and self.premark and cur.rel in self.shown and cur.rel not in self.state.decisions:
            self.state.set_decision(cur.rel, Decision.APAGAR)

    def decide(self, d: Decision) -> None:
        cur = self.current
        if cur is None:
            return
        self.state.set_decision(cur.rel, d)
        if self.index < self.total - 1:
            self.index += 1

    def next(self) -> None:
        if self.index < self.total - 1:
            self._confirm_current()
            self.index += 1

    def prev(self) -> None:
        if self.index > 0:
            self._confirm_current()
            self.index -= 1

    def finalize_current(self) -> None:
        self._confirm_current()

    def deletable(self) -> list[Photo]:
        return self.state.marked(self.universe)

    def apply_deleted(self, rels: list[str]) -> None:
        gone = set(rels)
        for rel in rels:
            self.state.set_decision(rel, Decision.APAGADA)
        cur = self.current
        self.photos = [p for p in self.photos if p.rel not in gone]
        self.universe = [p for p in self.universe if p.rel not in gone]
        if cur is not None and cur.rel not in gone and cur in self.photos:
            self.index = self.photos.index(cur)
        self.index = min(self.index, max(self.total - 1, 0))

    def counts(self) -> dict[str, int]:
        ds = [self.decision_of(p.rel) for p in self.photos]
        return {
            "manter": ds.count(Decision.MANTER),
            "apagar": ds.count(Decision.APAGAR),
            "vistas": sum(1 for p in self.photos if p.rel in self.state.decisions),
        }
