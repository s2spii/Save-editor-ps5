"""Éditeur de sauvegardes PS5 — noyau modulaire et modules de jeu.

Application de bureau Linux (et version web locale) pour importer, analyser,
modifier et exporter des sauvegardes PS5, avec une architecture à plugins. Le
module initial cible Dragon Ball Z: Kakarot.
"""

__version__ = "0.1.0"

from .core.session import SaveSession  # noqa: E402,F401
