"""Sauvegarde automatique du fichier original avant modification.

Exigence de sécurité du cahier des charges : l'application ne doit jamais
écraser une source sans confirmation, et un backup horodaté du fichier original
doit être créé avant toute modification.
"""

from __future__ import annotations

import hashlib
import shutil
from datetime import datetime
from pathlib import Path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def create_backup(source: Path, backup_dir: Path | None = None) -> Path:
    """Copie ``source`` vers un fichier ``.bak`` horodaté et le renvoie.

    Le backup est placé à côté du fichier source, ou dans ``backup_dir`` si
    fourni. Le nom inclut l'horodatage pour ne jamais écraser un backup existant.
    """
    source = Path(source)
    if not source.is_file():
        raise FileNotFoundError(f"Fichier source introuvable : {source}")

    target_dir = Path(backup_dir) if backup_dir else source.parent
    target_dir.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = target_dir / f"{source.name}.{stamp}.bak"

    # Garantit l'unicité même en cas d'appels rapprochés.
    counter = 1
    while backup_path.exists():
        backup_path = target_dir / f"{source.name}.{stamp}-{counter}.bak"
        counter += 1

    shutil.copy2(source, backup_path)
    return backup_path
