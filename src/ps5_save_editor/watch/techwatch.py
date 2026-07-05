"""Veille technique — mise à jour des compatibilités et signatures.

La scène PS5 (jailbreak, exploits kernel, save mounter, outils de debug) évolue
vite. Plutôt que de coder en dur une compatibilité, l'application maintient un
registre de compatibilité versionné, chargé depuis un fichier local et
actualisable. Ce module ne télécharge rien automatiquement : il fournit la
structure et l'API permettant d'intégrer des mises à jour au fil des évolutions,
sans dépendre d'un exploit ou d'un firmware unique.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional


@dataclass
class CompatibilityEntry:
    game_id: str
    schema_version: int
    firmware_notes: str = ""
    save_method: str = "decrypted-gvas"
    updated: str = field(default_factory=lambda: date.today().isoformat())


@dataclass
class CompatibilityRegistry:
    """Registre local des compatibilités et méthodes de sauvegarde connues."""

    entries: Dict[str, CompatibilityEntry] = field(default_factory=dict)
    source: Optional[Path] = None

    @classmethod
    def load(cls, path: Path) -> "CompatibilityRegistry":
        path = Path(path)
        data = json.loads(path.read_text(encoding="utf-8"))
        entries = {
            item["game_id"]: CompatibilityEntry(**item) for item in data.get("entries", [])
        }
        return cls(entries=entries, source=path)

    def save(self, path: Optional[Path] = None) -> None:
        target = Path(path or self.source)
        payload = {"entries": [vars(e) for e in self.entries.values()]}
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    def upsert(self, entry: CompatibilityEntry) -> None:
        self.entries[entry.game_id] = entry

    def get(self, game_id: str) -> Optional[CompatibilityEntry]:
        return self.entries.get(game_id)

    def list(self) -> List[CompatibilityEntry]:
        return list(self.entries.values())


def default_registry() -> CompatibilityRegistry:
    reg = CompatibilityRegistry()
    reg.upsert(
        CompatibilityEntry(
            game_id="dbz_kakarot",
            schema_version=1,
            firmware_notes=(
                "Compatibilité dépendante des méthodes de déchiffrement de "
                "sauvegarde disponibles côté console. La charge utile éditée est "
                "un conteneur GVAS Unreal Engine."
            ),
            save_method="decrypted-gvas",
        )
    )
    return reg
