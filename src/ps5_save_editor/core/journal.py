"""Journal / logs — traçabilité des actions (case « Journal / logs »).

Chaque opération significative (ouverture, modification de champ, création de
backup, export) est enregistrée avec un horodatage. Le journal peut être
consulté en mémoire et persisté en JSON Lines dans le dossier utilisateur.
"""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("ps5_save_editor")


@dataclass
class JournalEntry:
    action: str
    details: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def to_line(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)


class Journal:
    """Journal d'opérations mémoire + persistance JSONL optionnelle."""

    def __init__(self, path: Optional[Path] = None):
        self.entries: List[JournalEntry] = []
        self.path = Path(path) if path else None
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)

    def record(self, action: str, **details: Any) -> JournalEntry:
        entry = JournalEntry(action=action, details=details)
        self.entries.append(entry)
        logger.info("%s %s", action, details)
        if self.path:
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(entry.to_line() + "\n")
        return entry

    def tail(self, n: int = 20) -> List[JournalEntry]:
        return self.entries[-n:]

    def clear(self) -> None:
        self.entries.clear()
