"""Configuration et emplacements de stockage local.

Les profils et journaux sont isolés dans le dossier utilisateur (respect de la
norme XDG sous Linux), conformément à l'exigence d'isolement du stockage local.
"""

from __future__ import annotations

import os
from pathlib import Path

APP_NAME = "ps5-save-editor"


def _xdg(base_env: str, default: str) -> Path:
    root = os.environ.get(base_env)
    base = Path(root) if root else Path.home() / default
    return base / APP_NAME


def data_dir() -> Path:
    d = _xdg("XDG_DATA_HOME", ".local/share")
    d.mkdir(parents=True, exist_ok=True)
    return d


def config_dir() -> Path:
    d = _xdg("XDG_CONFIG_HOME", ".config")
    d.mkdir(parents=True, exist_ok=True)
    return d


def log_dir() -> Path:
    d = data_dir() / "logs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def backup_dir() -> Path:
    d = data_dir() / "backups"
    d.mkdir(parents=True, exist_ok=True)
    return d


def journal_path() -> Path:
    return log_dir() / "journal.jsonl"
