"""Interface de plugin de jeu (case « Profil jeu » de l'architecture).

Un plugin décrit les **règles spécifiques à un jeu** : comment détecter que la
sauvegarde lui appartient, et quels champs sont éditables avec leurs contraintes
de cohérence. Le noyau ne connaît aucun jeu en particulier : il ne manipule que
des :class:`GamePlugin`. Ajouter un jeu = ajouter un plugin, sans toucher au
noyau (architecture à plugins recommandée par le cahier des charges).

La spécification complète du format est décrite dans ``docs/plugin_spec.md``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, List, Optional

from ..core.gvas import GvasFile


@dataclass
class FieldType:
    """Catégories logiques d'un champ éditable (pour l'UI et la validation)."""

    INT = "int"
    FLOAT = "float"
    BOOL = "bool"
    STRING = "string"
    ENUM = "enum"


@dataclass
class EditableField:
    """Un champ modifiable exposé par un plugin.

    * ``path``      -- chemin GVAS (« a.b.c ») vers la propriété ;
    * ``label``     -- libellé lisible affiché dans l'UI ;
    * ``category``  -- regroupement (« Progression », « Ressources », ...) ;
    * ``kind``      -- :class:`FieldType` ;
    * ``minimum`` / ``maximum`` -- bornes de cohérence (facultatives) ;
    * ``choices``   -- valeurs autorisées pour un enum ;
    * ``help``      -- description courte.
    """

    path: str
    label: str
    category: str = "Général"
    kind: str = FieldType.INT
    minimum: Optional[float] = None
    maximum: Optional[float] = None
    choices: Optional[List[Any]] = None
    help: str = ""

    def validate(self, value: Any) -> tuple[bool, str]:
        """Contrôle de cohérence de la valeur saisie."""
        try:
            if self.kind == FieldType.INT:
                value = int(value)
            elif self.kind == FieldType.FLOAT:
                value = float(value)
            elif self.kind == FieldType.BOOL:
                if not isinstance(value, bool):
                    return False, "Valeur booléenne attendue."
        except (TypeError, ValueError):
            return False, f"Valeur invalide pour un champ {self.kind}."

        if self.choices is not None and value not in self.choices:
            return False, f"Valeur hors des choix autorisés : {self.choices}."
        if self.minimum is not None and value < self.minimum:
            return False, f"Valeur inférieure au minimum ({self.minimum})."
        if self.maximum is not None and value > self.maximum:
            return False, f"Valeur supérieure au maximum ({self.maximum})."
        return True, ""

    def coerce(self, value: Any) -> Any:
        """Convertit la valeur au type attendu par le format de sauvegarde."""
        if self.kind == FieldType.INT:
            return int(value)
        if self.kind == FieldType.FLOAT:
            return float(value)
        if self.kind == FieldType.BOOL:
            return bool(value)
        return value


@dataclass
class GameMetadata:
    """Métadonnées affichées après détection d'un jeu."""

    game_id: str
    display_name: str
    detected: bool
    extra: dict = field(default_factory=dict)


class GamePlugin:
    """Classe de base d'un plugin de jeu.

    Un plugin concret définit ``game_id``, ``display_name``, la liste des
    champs éditables, et la logique de détection. Les accès en lecture/écriture
    par défaut passent par les chemins GVAS ; un plugin peut les surcharger pour
    des formats plus exotiques.
    """

    game_id: str = "generic"
    display_name: str = "Jeu générique"
    # Sous-chaînes recherchées dans la classe SaveGame ou les noms de propriétés
    # pour reconnaître le jeu.
    detection_hints: List[str] = []

    def fields(self) -> List[EditableField]:
        """Liste des champs éditables. À surcharger par les plugins concrets."""
        return []

    def detect(self, gvas: GvasFile) -> bool:
        """Détermine si la sauvegarde appartient à ce jeu."""
        haystack = gvas.header.save_game_class.lower()
        prop_names = " ".join(p.name for p in gvas.properties).lower()
        for hint in self.detection_hints:
            h = hint.lower()
            if h in haystack or h in prop_names:
                return True
        return False

    def metadata(self, gvas: GvasFile) -> GameMetadata:
        return GameMetadata(
            game_id=self.game_id,
            display_name=self.display_name,
            detected=self.detect(gvas),
            extra={
                "engine_version": gvas.header.engine_version,
                "save_game_class": gvas.header.save_game_class,
                "property_count": len(gvas.properties),
            },
        )

    # -- Accès valeurs (surchargeable) ------------------------------------- #
    def read_field(self, gvas: GvasFile, field_def: EditableField) -> Any:
        return gvas.get_value(field_def.path)

    def write_field(self, gvas: GvasFile, field_def: EditableField, value: Any) -> bool:
        return gvas.set_value(field_def.path, field_def.coerce(value))
