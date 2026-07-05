"""Vérification d'intégrité avant/après modification.

Fournit un rapport d'intégrité comparant l'empreinte d'origine et l'état
courant, et vérifie qu'un buffer se ré-sérialise à l'identique (garantie
d'aller-retour sans perte du parser).
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from .gvas import GvasFile, is_gvas


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass
class IntegrityReport:
    is_gvas: bool
    roundtrip_ok: bool
    original_sha256: str
    reserialized_sha256: str
    property_count: int
    message: str = ""

    @property
    def ok(self) -> bool:
        return self.is_gvas and self.roundtrip_ok


def check_roundtrip(data: bytes) -> IntegrityReport:
    """Vérifie qu'un conteneur GVAS peut être relu et ré-écrit sans perte."""
    if not is_gvas(data):
        return IntegrityReport(
            is_gvas=False,
            roundtrip_ok=False,
            original_sha256=sha256(data),
            reserialized_sha256="",
            property_count=0,
            message="Le fichier n'est pas un conteneur GVAS.",
        )

    original = sha256(data)
    try:
        gvas = GvasFile.parse(data)
        reserialized = gvas.serialize()
    except Exception as exc:  # noqa: BLE001 -- on veut un rapport, pas un crash
        return IntegrityReport(
            is_gvas=True,
            roundtrip_ok=False,
            original_sha256=original,
            reserialized_sha256="",
            property_count=0,
            message=f"Échec de l'analyse : {exc}",
        )

    reserialized_hash = sha256(reserialized)
    ok = reserialized == data
    return IntegrityReport(
        is_gvas=True,
        roundtrip_ok=ok,
        original_sha256=original,
        reserialized_sha256=reserialized_hash,
        property_count=len(gvas.properties),
        message="Aller-retour identique." if ok else "Divergence après ré-sérialisation.",
    )
