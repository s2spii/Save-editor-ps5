"""Registre et découverte des plugins de jeu.

Le registre charge les plugins fournis avec l'application et détecte
automatiquement le plugin correspondant à une sauvegarde. Il constitue le point
d'extension de l'architecture modulaire : de nouveaux jeux sont ajoutés en
enregistrant leur :class:`GamePlugin`, sans modification du noyau.
"""

from __future__ import annotations

from typing import Dict, List, Optional

from ..core.gvas import GvasFile
from .base import GamePlugin


class PluginRegistry:
    def __init__(self):
        self._plugins: Dict[str, GamePlugin] = {}

    def register(self, plugin: GamePlugin) -> None:
        if plugin.game_id in self._plugins:
            raise ValueError(f"Plugin déjà enregistré : {plugin.game_id}")
        self._plugins[plugin.game_id] = plugin

    def get(self, game_id: str) -> Optional[GamePlugin]:
        return self._plugins.get(game_id)

    def all(self) -> List[GamePlugin]:
        return list(self._plugins.values())

    def detect(self, gvas: GvasFile) -> Optional[GamePlugin]:
        """Renvoie le premier plugin qui reconnaît la sauvegarde."""
        for plugin in self._plugins.values():
            if plugin.detect(gvas):
                return plugin
        return None


def build_default_registry() -> PluginRegistry:
    """Construit le registre avec les plugins livrés en standard."""
    registry = PluginRegistry()
    # Import différé pour éviter les cycles et faciliter le test unitaire.
    from .dbz_kakarot.plugin import DbzKakarotPlugin

    registry.register(DbzKakarotPlugin())
    return registry
