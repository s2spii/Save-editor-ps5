"""Session d'édition — moteur de modification + exporteur.

Cette classe relie les cases de l'architecture cible :

* Parser de sauvegarde  -> :mod:`gvas`
* Profil jeu            -> plugin détecté via le registre
* Moteur de modification -> :meth:`set_field` (validation, coercition, historique)
* Exporteur            -> :meth:`export` (reconstitution du fichier final)
* Journal / logs        -> :class:`Journal`
* Sécurité             -> backup auto, intégrité, undo/redo

Le déchiffrement / re-signature PS5 sort du périmètre : la session opère sur la
charge utile GVAS déchiffrée. Tout octet situé avant le conteneur GVAS (par
exemple un en-tête de conteneur propriétaire) est conservé et ré-émis tel quel
lors de l'export, garantissant une reconstitution fidèle.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..plugins.base import EditableField, GamePlugin
from ..plugins.registry import PluginRegistry, build_default_registry
from .backup import create_backup, sha256_file
from .gvas import MAGIC, GvasFile
from .history import Change, History
from .integrity import IntegrityReport, check_roundtrip
from .journal import Journal


class SaveEditError(Exception):
    """Erreur métier lisible remontée à l'interface."""


@dataclass
class FieldView:
    """Vue d'un champ éditable prête à afficher dans l'UI."""

    field: EditableField
    value: Any
    present: bool  # la propriété existe-t-elle réellement dans la sauvegarde ?


class SaveSession:
    def __init__(
        self,
        registry: Optional[PluginRegistry] = None,
        journal: Optional[Journal] = None,
    ):
        self.registry = registry or build_default_registry()
        self.journal = journal or Journal()
        self.history = History()

        self.path: Optional[Path] = None
        self.original_bytes: bytes = b""
        self.prefix: bytes = b""  # octets éventuels avant le conteneur GVAS
        self.gvas: Optional[GvasFile] = None
        self.plugin: Optional[GamePlugin] = None

    # ------------------------------------------------------------------ #
    # Chargement / détection
    # ------------------------------------------------------------------ #
    def load(self, path: Path, plugin_id: Optional[str] = None) -> None:
        path = Path(path)
        data = path.read_bytes()
        idx = data.find(MAGIC)
        if idx < 0:
            raise SaveEditError(
                "Aucun conteneur GVAS trouvé. La sauvegarde est peut-être "
                "chiffrée : elle doit d'abord être déchiffrée côté console."
            )

        self.path = path
        self.original_bytes = data
        self.prefix = data[:idx]
        try:
            self.gvas = GvasFile.parse(data[idx:])
        except Exception as exc:  # noqa: BLE001
            raise SaveEditError(f"Échec de l'analyse GVAS : {exc}") from exc

        if plugin_id:
            self.plugin = self.registry.get(plugin_id)
            if self.plugin is None:
                raise SaveEditError(f"Plugin inconnu : {plugin_id}")
        else:
            self.plugin = self.registry.detect(self.gvas)

        self.history.clear()
        self.journal.record(
            "load",
            path=str(path),
            plugin=self.plugin.game_id if self.plugin else None,
            size=len(data),
            prefix_bytes=len(self.prefix),
        )

    def load_bytes(self, data: bytes, plugin_id: Optional[str] = None) -> None:
        """Variante de :meth:`load` à partir d'octets (tests, version web)."""
        idx = data.find(MAGIC)
        if idx < 0:
            raise SaveEditError("Aucun conteneur GVAS trouvé.")
        self.path = None
        self.original_bytes = data
        self.prefix = data[:idx]
        self.gvas = GvasFile.parse(data[idx:])
        self.plugin = (
            self.registry.get(plugin_id) if plugin_id else self.registry.detect(self.gvas)
        )
        self.history.clear()

    # ------------------------------------------------------------------ #
    # Métadonnées / champs
    # ------------------------------------------------------------------ #
    def metadata(self) -> Dict[str, Any]:
        self._require_loaded()
        meta: Dict[str, Any] = {
            "path": str(self.path) if self.path else None,
            "engine_version": self.gvas.header.engine_version,
            "save_game_class": self.gvas.header.save_game_class,
            "property_count": len(self.gvas.properties),
            "plugin": None,
        }
        if self.plugin:
            pm = self.plugin.metadata(self.gvas)
            meta["plugin"] = {
                "game_id": pm.game_id,
                "display_name": pm.display_name,
                "detected": pm.detected,
            }
        return meta

    def field_views(self) -> List[FieldView]:
        """Champs éditables du plugin avec leur valeur courante."""
        self._require_loaded()
        if not self.plugin:
            return []
        views: List[FieldView] = []
        for fd in self.plugin.fields():
            prop = self.gvas.get(fd.path)
            views.append(
                FieldView(field=fd, value=None if prop is None else prop.value, present=prop is not None)
            )
        return views

    # ------------------------------------------------------------------ #
    # Moteur de modification
    # ------------------------------------------------------------------ #
    def set_field(self, path: str, value: Any) -> None:
        """Modifie un champ avec validation, coercition, historique et journal."""
        self._require_loaded()
        if not self.plugin:
            raise SaveEditError("Aucun profil de jeu détecté pour cette sauvegarde.")

        field_def = self._field_by_path(path)
        if field_def is None:
            raise SaveEditError(f"Champ non exposé par le profil : {path}")

        ok, reason = field_def.validate(value)
        if not ok:
            raise SaveEditError(f"Validation échouée pour « {field_def.label} » : {reason}")

        prop = self.gvas.get(path)
        if prop is None:
            raise SaveEditError(
                f"La propriété « {path} » est absente de cette sauvegarde. "
                "Le schéma du plugin doit peut-être être recalibré."
            )

        old_value = prop.value
        coerced = field_def.coerce(value)
        if not self.plugin.write_field(self.gvas, field_def, coerced):
            raise SaveEditError(f"Écriture impossible sur « {path} ».")

        self.history.push(Change(path=path, old_value=old_value, new_value=coerced, label=field_def.label))
        self.journal.record("set_field", path=path, old=old_value, new=coerced)

    def undo(self) -> Optional[Change]:
        self._require_loaded()
        change = self.history.undo(self._apply_raw)
        if change:
            self.journal.record("undo", path=change.path, value=change.old_value)
        return change

    def redo(self) -> Optional[Change]:
        self._require_loaded()
        change = self.history.redo(self._apply_raw)
        if change:
            self.journal.record("redo", path=change.path, value=change.new_value)
        return change

    def _apply_raw(self, path: str, value: Any) -> None:
        self.gvas.set_value(path, value)

    # ------------------------------------------------------------------ #
    # Intégrité / export
    # ------------------------------------------------------------------ #
    def integrity(self) -> IntegrityReport:
        """Vérifie l'aller-retour sans perte de la charge GVAS courante."""
        self._require_loaded()
        return check_roundtrip(self.gvas.serialize())

    def serialize(self) -> bytes:
        """Reconstitue le fichier final complet (préfixe + conteneur GVAS)."""
        self._require_loaded()
        return self.prefix + self.gvas.serialize()

    def export(
        self,
        target: Path,
        backup: bool = True,
        overwrite_source: bool = False,
    ) -> Dict[str, Any]:
        """Écrit la sauvegarde modifiée.

        * un backup horodaté du fichier source est créé si ``backup`` ;
        * l'écrasement de la source est refusé sauf ``overwrite_source`` explicite.
        """
        self._require_loaded()
        target = Path(target)

        if (
            self.path
            and target.resolve() == self.path.resolve()
            and not overwrite_source
        ):
            raise SaveEditError(
                "Refus d'écraser la sauvegarde source sans confirmation explicite "
                "(overwrite_source=True requis)."
            )

        backup_path = None
        if backup and self.path and self.path.is_file():
            backup_path = create_backup(self.path)
            self.journal.record("backup", source=str(self.path), backup=str(backup_path))

        data = self.serialize()
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

        result = {
            "target": str(target),
            "backup": str(backup_path) if backup_path else None,
            "size": len(data),
            "sha256": sha256_file(target),
        }
        self.journal.record("export", **result)
        return result

    # ------------------------------------------------------------------ #
    # Utilitaires
    # ------------------------------------------------------------------ #
    def _require_loaded(self) -> None:
        if self.gvas is None:
            raise SaveEditError("Aucune sauvegarde chargée.")

    def _field_by_path(self, path: str) -> Optional[EditableField]:
        if not self.plugin:
            return None
        for fd in self.plugin.fields():
            if fd.path == path:
                return fd
        return None
