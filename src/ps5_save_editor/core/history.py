"""Historique d'annulation (undo/redo) des modifications de champs.

Chaque modification est enregistrée comme un triplet (chemin, ancienne valeur,
nouvelle valeur), ce qui permet d'annuler / rétablir les dernières actions
comme l'exige le cahier des charges.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, List, Optional


@dataclass
class Change:
    path: str
    old_value: Any
    new_value: Any
    label: str = ""


class History:
    """Pile d'annulation/rétablissement bornée."""

    def __init__(self, limit: int = 100):
        self._undo: List[Change] = []
        self._redo: List[Change] = []
        self.limit = limit

    def push(self, change: Change) -> None:
        self._undo.append(change)
        if len(self._undo) > self.limit:
            self._undo.pop(0)
        self._redo.clear()

    @property
    def can_undo(self) -> bool:
        return bool(self._undo)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo)

    def undo(self, apply: Callable[[str, Any], None]) -> Optional[Change]:
        if not self._undo:
            return None
        change = self._undo.pop()
        apply(change.path, change.old_value)
        self._redo.append(change)
        return change

    def redo(self, apply: Callable[[str, Any], None]) -> Optional[Change]:
        if not self._redo:
            return None
        change = self._redo.pop()
        apply(change.path, change.new_value)
        self._undo.append(change)
        return change

    def clear(self) -> None:
        self._undo.clear()
        self._redo.clear()
