"""Module de jeu Dragon Ball Z: Kakarot (livrable initial de la V1).

DBZ Kakarot est un jeu Unreal Engine : ses sauvegardes sont des conteneurs
GVAS. Ce plugin déclare les champs éditables (progression, ressources,
statistiques) au moyen d'un schéma JSON externe (``fields.json``), ce qui permet
d'ajuster les chemins de propriétés au fil de la veille technique sans modifier
le code.

Important : les chemins livrés constituent un **modèle fonctionnel** à calibrer
sur de vraies sauvegardes déchiffrées. Le schéma peut être remplacé à chaud via
:meth:`load_schema` (par exemple depuis un fichier fourni par l'utilisateur ou
téléchargé par le module de veille technique).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import List, Optional

from ..base import EditableField, GamePlugin

_SCHEMA_PATH = Path(__file__).with_name("fields.json")


def _load_fields_from_schema(schema: dict) -> List[EditableField]:
    fields: List[EditableField] = []
    for item in schema.get("fields", []):
        fields.append(
            EditableField(
                path=item["path"],
                label=item.get("label", item["path"]),
                category=item.get("category", "Général"),
                kind=item.get("kind", "int"),
                minimum=item.get("minimum"),
                maximum=item.get("maximum"),
                choices=item.get("choices"),
                help=item.get("help", ""),
            )
        )
    return fields


class DbzKakarotPlugin(GamePlugin):
    game_id = "dbz_kakarot"
    display_name = "Dragon Ball Z: Kakarot"
    detection_hints = ["Kakarot", "DBZ", "DragonBall", "SaveGame_Kakarot"]

    def __init__(self, schema_path: Optional[Path] = None):
        self._schema_path = Path(schema_path) if schema_path else _SCHEMA_PATH
        self._schema = json.loads(self._schema_path.read_text(encoding="utf-8"))
        self.display_name = self._schema.get("display_name", self.display_name)
        hints = self._schema.get("detection_hints")
        if hints:
            self.detection_hints = hints
        self._fields = _load_fields_from_schema(self._schema)

    def load_schema(self, schema_path: Path) -> None:
        """Recharge le schéma de champs depuis un fichier JSON externe."""
        schema = json.loads(Path(schema_path).read_text(encoding="utf-8"))
        self._schema = schema
        self.display_name = schema.get("display_name", self.display_name)
        if schema.get("detection_hints"):
            self.detection_hints = schema["detection_hints"]
        self._fields = _load_fields_from_schema(schema)

    def fields(self) -> List[EditableField]:
        return list(self._fields)

    @property
    def schema_version(self) -> int:
        return int(self._schema.get("schema_version", 0))
